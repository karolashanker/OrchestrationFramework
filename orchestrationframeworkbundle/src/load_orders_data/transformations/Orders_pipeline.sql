-------------------------------------------
-- Create Bronze Table --
----------------------------------------------
CREATE OR REFRESH STREAMING TABLE bronze.Orders_Bronze
AS
SELECT *,
current_timestamp() AS process_time,
_metadata.file_name as source_file
FROM STREAM read_files(
     "/Volumes/customerorders/bronze/raw/orders/",
     format => 'JSON'
);


-------------------------------------------
-- Create Silver Table --
----------------------------------------------
CREATE OR REFRESH STREAMING TABLE silver.Orders_Silver
(
     CONSTRAINT VALID_payment_method EXPECT(payment_method IN ('credit_card', 'debit_card', 'Net Banking')),
     CONSTRAINT VALID_OrderDate EXPECT(Order_timestamp<"05-01-2026") ON VIOLATION DROP ROW,
     CONSTRAINT VALID_CustomerID EXPECT (customer_id IS NOT NULL) ON VIOLATION FAIL UPDATE

)
AS
SELECT order_id,
timestamp(order_date) as Order_timestamp,
currency,
customer_id,
payment_method,
total_amount
FROM STREAM bronze.Orders_Bronze;

-------------------------------------------
-- Create Gold Table --
----------------------------------------------
CREATE OR REFRESH Materialized VIEW gold.Orders_Gold
AS
SELECT 
DATE(Order_timestamp) AS Order_Date ,
COUNT(1) AS Total_Orders
FROM silver.Orders_Silver
GROUP BY DATE(Order_timestamp)