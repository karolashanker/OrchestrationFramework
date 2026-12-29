"""On-the-fly creation and start of Lakeflow Spark Declarative Pipelines.

``DeclarativePipelineCreator`` wraps the Pipelines REST API so a notebook
or job can create a pipeline from workspace source folders and start an
update, without hand-writing the settings JSON.

Example::

    from helper.pipeline_creator import DeclarativePipelineCreator

    my_catalog = "main"
    pipeline = DeclarativePipelineCreator(
        pipeline_name=f"sdk_health_etl_{my_catalog}",
        catalog_name=my_catalog,
        schema_name="dev_ops",
        root_path_folder_name="src",
        source_folder_names=[
            "src/sdp/**",
            "tests/integration_test/**",
        ],
        configuration={
            "target": "development",
            "raw_data_path": f"/Volumes/{my_catalog}/dev_ops/health",
        },
    )

    pipeline.create_pipeline()   # returns the new pipeline_id
    pipeline.start_pipeline()    # returns the update_id
"""

import os

_TEST_SEGMENTS = ("tests", "test")


class DeclarativePipelineCreator:
    """Create a Lakeflow Spark Declarative Pipeline and start its updates.

    Args:
        pipeline_name: friendly name of the pipeline, e.g.
            "sdk_health_etl_main".
        catalog_name: Unity Catalog catalog the pipeline publishes to.
        schema_name: default schema the pipeline publishes to.
        root_path_folder_name: folder that becomes the pipeline root path
            (the UI editor root; also added to ``sys.path`` when pipeline
            code executes). Relative to ``base_path`` unless it starts
            with "/".
        source_folder_names: glob patterns of the folders/files that hold
            the pipeline code, e.g. ["src/sdp/**"]. Patterns relative to
            ``base_path`` are normalized to the pipeline root; folders
            whose first path segment is "tests" or "test" are attached
            as test sources (they run only in test-only updates, not
            with the data).
        configuration: string key/value parameters readable inside the
            pipeline with ``spark.conf.get("<key>")``. Values are stored
            as strings.
        base_path: absolute /Workspace path that relative arguments
            (root folder, glob patterns) resolve against. Defaults to the
            calling user's home (/Workspace/Users/<user>).
        parent_path: workspace folder the pipeline is attached to in the
            file tree. Defaults to ``base_path``.
        serverless: run the pipeline on serverless compute (recommended;
            requires the ADVANCED edition, set automatically).
    """

    def __init__(self, pipeline_name: str, catalog_name: str, schema_name: str,
                 root_path_folder_name: str = "src",
                 source_folder_names=None,
                 configuration: dict = None,
                 base_path: str = None,
                 parent_path: str = None,
                 serverless: bool = True):
        if not pipeline_name or not catalog_name or not schema_name:
            raise ValueError("pipeline_name, catalog_name and schema_name are required")

        self.pipeline_name = pipeline_name
        self.catalog_name = catalog_name
        self.schema_name = schema_name
        self.root_path_folder_name = root_path_folder_name
        self.source_folder_names = list(source_folder_names or [])
        self.configuration = dict(configuration or {})
        self.serverless = serverless
        self.pipeline_id = None
        self.update_id = None
        self._client = None

        if base_path is None:
            base_path = self._default_base_path()
        self.base_path = base_path.rstrip("/")
        self.parent_path = parent_path or self.base_path
        self.root_path = (root_path_folder_name if root_path_folder_name.startswith("/")
                          else f"{self.base_path}/{root_path_folder_name.strip('/')}")

    def _workspace_client(self):
        if self._client is None:
            from databricks.sdk import WorkspaceClient
            self._client = WorkspaceClient()
        return self._client

    def _default_base_path(self) -> str:
        user = self._workspace_client().current_user.me().user_name
        return f"/Workspace/Users/{user}"

    def _is_test_pattern(self, pattern: str) -> bool:
        return pattern.strip("/").split("/")[0] in _TEST_SEGMENTS

    def _to_root_relative(self, pattern: str) -> str:
        """Convert a base-relative or absolute glob to one relative to the
        pipeline root path, as the Pipelines API expects. Patterns that
        resolve outside the root are passed through as absolute paths."""
        pattern = pattern.strip()
        if not pattern.startswith("/"):
            pattern = f"{self.base_path}/{pattern}"
        relative = os.path.relpath(pattern, self.root_path)
        if relative.startswith(".."):
            return pattern
        return relative

    def _build_settings(self) -> dict:
        """Assemble the Pipelines API settings from the constructor args."""
        libraries = []
        test_sources = []
        for pattern in self.source_folder_names:
            if self._is_test_pattern(pattern):
                test_sources.append({"glob": {"include": self._to_root_relative(pattern)}})
            else:
                libraries.append({"glob": {"include": self._to_root_relative(pattern)}})

        settings = {
            "name": self.pipeline_name,
            "catalog": self.catalog_name,
            "schema": self.schema_name,
            "root_path": self.root_path,
            "configuration": {key: str(value) for key, value in self.configuration.items()},
            "libraries": libraries,
            "serverless": self.serverless,
        }
        if self.serverless:
            settings["edition"] = "ADVANCED"
        if test_sources:
            settings["testing"] = {"sources": test_sources}
        if self.parent_path:
            settings["parent_path"] = self.parent_path
        return settings

    def create_pipeline(self, dry_run: bool = False):
        """Create the pipeline and return its pipeline_id.

        With ``dry_run=True`` no pipeline is created; the effective
        settings (with server defaults filled in) are returned instead,
        which is handy for verifying the configuration first.
        """
        settings = self._build_settings()
        if dry_run:
            settings["dry_run"] = True

        response = self._workspace_client().api_client.do(
            "POST", "/api/2.0/pipelines", body=settings)
        if dry_run:
            return response.get("effective_settings", response)

        self.pipeline_id = response["pipeline_id"]
        print(f"Pipeline '{self.pipeline_name}' created: {self.pipeline_id}")
        return self.pipeline_id

    def start_pipeline(self, development: bool = False, full_refresh: bool = False,
                       validate_only: bool = False) -> str:
        """Start an update of the created pipeline and return the update_id.

        Args:
            development: run in development mode (reuses compute for
                faster iteration; recommended while testing changes).
            full_refresh: reset all tables before running. Expensive and
                can lose data - only when explicitly needed.
            validate_only: validate the pipeline source without
                materializing or publishing any datasets.

        ``create_pipeline`` must have been called first.
        """
        if not self.pipeline_id:
            raise RuntimeError("No pipeline to start - call create_pipeline() first")

        body = {"cause": "USER_ACTION"}
        if development:
            body["development"] = True
        if full_refresh:
            body["full_refresh"] = True
        if validate_only:
            body["validate_only"] = True

        response = self._workspace_client().api_client.do(
            "POST", f"/api/2.0/pipelines/{self.pipeline_id}/updates", body=body)
        self.update_id = response["update_id"]
        print(f"Pipeline update started: {self.update_id}")
        return self.update_id


def wait_for_pipeline_update(pipeline_name: str,
                             timeout_minutes: int = 20,
                             poll_seconds: int = 20,
                             raise_on_failure: bool = True,
                             client=None) -> str:
    """Wait for the latest update of a named pipeline to finish.

    Resolves the pipeline by its name (no need to keep the pipeline_id
    around), then polls until the most recent update reaches a terminal
    state - so it is safe to query the tables the pipeline creates only
    after this returns.

    Example::

        state = wait_for_pipeline_update("sdk_health_etl_main")
        # only reached when state == "COMPLETED"

    Args:
        pipeline_name: exact name of the pipeline (as shown in the
            Pipelines UI).
        timeout_minutes: give up after this many minutes.
        poll_seconds: seconds between status checks (default 20).
        raise_on_failure: when True (default), a FAILED or CANCELED
            update raises RuntimeError; when False, the state string is
            returned instead and only a timeout raises.
        client: optional pre-built WorkspaceClient (mainly for tests).

    Returns the terminal state: "COMPLETED" (or "FAILED"/"CANCELED"
    when ``raise_on_failure`` is False).
    """
    import math
    import time

    if poll_seconds < 1:
        raise ValueError("poll_seconds must be at least 1")
    if client is None:
        from databricks.sdk import WorkspaceClient
        client = WorkspaceClient()

    # Resolve the name to a pipeline_id (exact match).
    matches = [p for p in client.pipelines.list_pipelines(
        filter=f"name LIKE '{pipeline_name}'") if p.name == pipeline_name]
    if not matches:
        raise ValueError(f"No pipeline named '{pipeline_name}' was found")
    if len(matches) > 1:
        raise ValueError(
            f"Multiple pipelines named '{pipeline_name}': "
            + ", ".join(p.pipeline_id for p in matches))
    pipeline_id = matches[0].pipeline_id

    terminal = ("COMPLETED", "FAILED", "CANCELED")
    state = None
    for _ in range(max(1, math.ceil(timeout_minutes * 60 / poll_seconds))):
        latest = (client.pipelines.get(pipeline_id).latest_updates or [None])[0]
        state = latest.state.value if latest and latest.state else None
        print(f"Pipeline update state: {state}")
        if state in terminal:
            break
        time.sleep(poll_seconds)

    if state not in terminal:
        raise TimeoutError(
            f"Pipeline '{pipeline_name}' update did not finish within "
            f"{timeout_minutes} minutes (last state: {state}).")
    if state != "COMPLETED":
        message = (f"The pipeline update for '{pipeline_name}' ended in "
                   f"state {state}. Open the pipeline UI to review the error.")
        if raise_on_failure:
            raise RuntimeError(message)
        print(message)
    return state


def obtain_pipeline_id_or_create_if_not_exists(pipeline_name: str,
                                               start_on_create: bool = True,
                                               client=None,
                                               **creator_kwargs) -> str:
    """Return the pipeline_id for ``pipeline_name``, creating it if missing.

    Checks whether a Spark Declarative Pipeline with this name already
    exists. If it does, its pipeline_id is returned as-is. If it does
    not, a new pipeline is built from ``creator_kwargs`` (the arguments
    of ``DeclarativePipelineCreator``: catalog_name, schema_name,
    root_path_folder_name, source_folder_names, configuration, ...),
    created and started, and the new pipeline_id is returned.

    Example::

        pipeline_id = obtain_pipeline_id_or_create_if_not_exists(
            "sdk_health_etl_main",
            catalog_name=my_catalog,
            schema_name="dev_ops",
            root_path_folder_name="src",
            source_folder_names=["src/sdp/**", "tests/integration_test/**"],
            configuration={"target": "development",
                           "raw_data_path": f"/Volumes/{my_catalog}/dev_ops/health"},
        )

    Args:
        pipeline_name: exact pipeline name to look up or create.
        start_on_create: when a new pipeline is created, also start its
            first update (default True, as the pipeline is useless until
            it has run once).
        client: optional pre-built WorkspaceClient (mainly for tests).
        creator_kwargs: forwarded to ``DeclarativePipelineCreator`` when
            the pipeline does not exist yet (``pipeline_name`` excluded).
    """
    if client is None:
        from databricks.sdk import WorkspaceClient
        client = WorkspaceClient()

    matches = [p for p in client.pipelines.list_pipelines(
        filter=f"name LIKE '{pipeline_name}'") if p.name == pipeline_name]
    if matches:
        if len(matches) > 1:
            raise ValueError(
                f"Multiple pipelines named '{pipeline_name}': "
                + ", ".join(p.pipeline_id for p in matches))
        print(f"Pipeline found and pipeline id has been stored: {matches[0].pipeline_id}")
        return matches[0].pipeline_id

    creator = DeclarativePipelineCreator(pipeline_name=pipeline_name, **creator_kwargs)
    creator._client = client
    creator.create_pipeline()
    if start_on_create:
        creator.start_pipeline()
    return creator.pipeline_id
