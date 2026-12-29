"""Lakeflow Job creation helpers for the OrchestrationFramework project.

``create_job`` builds a multi-task job from plain dict task specs - the
SDK object construction (jobs.Task, NotebookTask, PipelineTask,
TaskDependency) is handled for you. Tasks are wired by dependencies and
job parameters can be declared alongside.

Example (the classic unit-tests -> pipeline -> visualization chain)::

    from helper.job_creator import create_job

    job_id = create_job(
        job_name="Final Workflow SDK",
        description="Health ETL demonstration job",
        tasks=[
            {"task_key": "Unit_Tests",
             "notebook_path": f"{project}/Run Unit Tests"},
            {"task_key": "Health_ETL",
             "pipeline_id": my_pipeline_id,
             "full_refresh": True,
             "depends_on": ["Unit_Tests"]},
            {"task_key": "Visualization",
             "notebook_path": f"{project}/src/Final Visualization",
             "base_parameters": {"catalog_name": my_catalog},
             "depends_on": ["Health_ETL"]},
        ],
        parameters={"target": "development", "catalog_name": my_catalog},
    )
"""


def _build_task(spec: dict, known_keys: set, jobs_service):
    """Convert one task-spec dict into a jobs.Task object."""
    key = spec.get("task_key")
    if not key:
        raise ValueError(f"Task spec is missing 'task_key': {spec}")

    task_kwargs = {
        "task_key": key,
        "timeout_seconds": spec.get("timeout_seconds", 0),
    }
    if spec.get("description"):
        task_kwargs["description"] = spec["description"]

    dependencies = spec.get("depends_on") or []
    unknown = [d for d in dependencies if d not in known_keys]
    if unknown:
        raise ValueError(
            f"Task '{key}' depends on unknown task key(s): {unknown}. "
            f"Known keys: {sorted(known_keys)}")
    if dependencies:
        task_kwargs["depends_on"] = [
            jobs_service.TaskDependency(task_key=d) for d in dependencies]

    if spec.get("notebook_path"):
        notebook_kwargs = {"notebook_path": spec["notebook_path"]}
        if spec.get("base_parameters"):
            # Notebook parameters are strings in the Jobs API.
            notebook_kwargs["base_parameters"] = {
                name: str(value) for name, value in spec["base_parameters"].items()}
        task_kwargs["notebook_task"] = jobs_service.NotebookTask(**notebook_kwargs)
    elif spec.get("pipeline_id"):
        task_kwargs["pipeline_task"] = jobs_service.PipelineTask(
            pipeline_id=spec["pipeline_id"],
            full_refresh=bool(spec.get("full_refresh", False)))
    else:
        raise ValueError(
            f"Task '{key}' needs either 'notebook_path' or 'pipeline_id'")

    return jobs_service.Task(**task_kwargs)


def create_job(job_name: str,
               tasks,
               parameters: dict = None,
               description: str = None,
               email_recipients=None,
               client=None) -> int:
    """Create a Lakeflow Job from task specs and return its job_id.

    Args:
        job_name: unique name for the job. Raises ValueError when a job
            with this name already exists (rename or delete it first).
        tasks: list of task-spec dicts. Each needs "task_key" plus
            either "notebook_path" (with optional "base_parameters") or
            "pipeline_id" (with optional "full_refresh", default False).
            Optional per task: "depends_on" (list of earlier task
            keys), "description", "timeout_seconds" (default 0).
        parameters: job parameters as {name: default}; values are stored
            as strings and overridable at run time.
        description: job description.
        email_recipients: address or list of addresses emailed when a
            run fails.
        client: optional pre-built WorkspaceClient (mainly for tests).

    Returns the new job_id.
    """
    from databricks.sdk.service import jobs as jobs_service

    if client is None:
        from databricks.sdk import WorkspaceClient
        client = WorkspaceClient()
    if not tasks:
        raise ValueError("tasks must not be empty")

    # Error if the job name already exists.
    for job in client.jobs.list():
        if job.settings and job.settings.name == job_name:
            raise ValueError(
                f"You already have a job with the same name '{job_name}'. "
                "Please manually delete the job or pick another name.")

    known_keys = {spec["task_key"] for spec in tasks}
    task_objects = [_build_task(spec, known_keys, jobs_service) for spec in tasks]

    create_kwargs = {
        "name": job_name,
        "tasks": task_objects,
    }
    if description:
        create_kwargs["description"] = description
    if parameters:
        create_kwargs["parameters"] = [
            jobs_service.JobParameterDefinition(name=name, default=str(value))
            for name, value in parameters.items()]
    if email_recipients:
        recipients = ([email_recipients] if isinstance(email_recipients, str)
                      else list(email_recipients))
        create_kwargs["email_notifications"] = jobs_service.JobEmailNotifications(
            on_failure=recipients)

    created = client.jobs.create(**create_kwargs)
    print(f"Job '{job_name}' created with {len(task_objects)} task(s): {created.job_id}")
    return created.job_id
