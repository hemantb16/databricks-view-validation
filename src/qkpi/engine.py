"""Two thin adapters so the same SQL and Python run on Databricks (Spark) and locally (DuckDB).

Everything else in the project only calls `engine.sql(query)` and `engine.write(df, table)`.
SQL text uses `{catalog}` as the only placeholder; it is replaced before running.
"""
from pathlib import Path

SCHEMAS = ["qkpi_bronze", "qkpi_silver", "qkpi_gold", "qkpi_quality"]


class Engine:
    name = "base"

    def __init__(self, catalog):
        self.catalog = catalog

    def fill(self, query):
        return query.replace("{catalog}", self.catalog)

    def run_file(self, path):
        """Run every statement of a .sql file (statements separated by ';' at line end)."""
        text = Path(path).read_text(encoding="utf-8")
        for stmt in text.split(";\n"):
            if any(line.strip() and not line.strip().startswith("--") for line in stmt.splitlines()):
                self.sql(stmt)

    def create_schemas(self):
        for s in SCHEMAS:
            self.sql(f"CREATE SCHEMA IF NOT EXISTS {{catalog}}.{s}")

    def exists(self, table):
        try:
            self.sql(f"SELECT 1 FROM {table} LIMIT 1")
            return True
        except Exception:
            return False


class SparkEngine(Engine):
    name = "Databricks (Spark SQL, Delta)"

    def __init__(self, spark, catalog="workspace"):
        super().__init__(catalog)
        self.spark = spark

    def sql(self, query):
        return [tuple(r) for r in self.spark.sql(self.fill(query)).collect()]

    def query_df(self, query):
        return self.spark.sql(self.fill(query)).toPandas()

    def write(self, df, table, mode="overwrite"):
        # saveAsTable creates a managed Delta table registered in Unity Catalog.
        (self.spark.createDataFrame(df).write.mode(mode)
         .option("overwriteSchema", "true").saveAsTable(self.fill(table)))


class DuckEngine(Engine):
    name = "local DuckDB"

    def __init__(self, path, catalog="workspace"):
        import duckdb
        super().__init__(catalog)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.con = duckdb.connect()
        # The attached file plays the role of the Unity Catalog catalog.
        self.con.execute(f"ATTACH '{Path(path).as_posix()}' AS {catalog}")

    def sql(self, query):
        return self.con.execute(self.fill(query)).fetchall()

    def query_df(self, query):
        return self.con.execute(self.fill(query)).df()

    def write(self, df, table, mode="overwrite"):
        table = self.fill(table)
        self.con.register("_df", df)
        if mode == "append" and self.exists(table):
            self.con.execute(f"INSERT INTO {table} BY NAME SELECT * FROM _df")
        else:
            self.con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM _df")
        self.con.unregister("_df")
