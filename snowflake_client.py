import snowflake.connector
import pandas as pd
from typing import List, Dict, Any, Optional

class SnowflakeClient:
    def __init__(self):
        self.conn = None
        self.cursor = None

    def connect(self, user, password, account, warehouse, totp=None, role=None):
        """
        Establishes a connection to Snowflake.
        """
        connect_params = {
            "user": user,
            "password": password,
            "account": account,
            "warehouse": warehouse,
            "authenticator": "snowflake", # Default
        }
        
        if totp:
            connect_params["authenticator"] = "USERNAME_PASSWORD_MFA"
            connect_params["passcode"] = totp
        
        if role:
            connect_params["role"] = role

        try:
            self.conn = snowflake.connector.connect(**connect_params)
            self.cursor = self.conn.cursor()
            return True, "Connected successfully."
        except Exception as e:
            return False, str(e)

    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Executes a SQL query and returns the result as a Pandas DataFrame.
        Uses a fresh cursor for each execution to support concurrency.
        """
        cursor = None
        try:
            print(f"\n[SnowflakeClient] Executing Query:\n{query.strip()}\n")
            cursor = self.conn.cursor()
            cursor.execute(query)
            # Fetch all results
            result = cursor.fetchall()
            # Get column names
            if cursor.description:
                columns = [col[0] for col in cursor.description]
                return pd.DataFrame(result, columns=columns)
            else:
                return pd.DataFrame() # For queries like USE DATABASE
        except Exception as e:
            raise Exception(f"Query execution failed: {str(e)}")
        finally:
            if cursor:
                cursor.close()

    def list_databases(self) -> List[str]:
        """Lists available databases."""
        df = self.execute_query("SHOW DATABASES")
        return df['name'].tolist()

    def list_schemas(self, database: str) -> List[str]:
        """Lists schemas in a specific database."""
        self.execute_query(f"USE DATABASE {database}")
        df = self.execute_query("SHOW SCHEMAS")
        return df['name'].tolist()

    def list_tables(self, database: str, schema: str) -> List[str]:
        """Lists tables in a specific schema."""
        self.execute_query(f"USE DATABASE {database}")
        self.execute_query(f"USE SCHEMA {schema}")
        df = self.execute_query("SHOW TABLES")
        return df['name'].tolist()

    def get_table_details(self, database: str, schema: str, table_names: List[str]) -> str:
        """
        Optimized batch retrieval of table schemas AND sample data.
        Fetches column details and 3 sample rows for ALL provided table names in parallel.
        """
        if not table_names:
            return "No tables specified."

        # Guardrail: Limit to 5 tables to prevent performance issues
        if len(table_names) > 5:
            table_names = table_names[:5]

        import concurrent.futures

        def get_table_info(table_name):
            """
            Worker function to fetch both Schema (via DESCRIBE) and Sample Data (via SELECT)
            for a single table.
            """
            result_str = ""
            try:
                # 1. Fetch Schema using DESCRIBE TABLE (Faster than INFORMATION_SCHEMA)
                desc_query = f"DESCRIBE TABLE {database}.{schema}.{table_name}"
                desc_df = self.execute_query(desc_query)
                
                if not desc_df.empty:
                    cols = []
                    # DESCRIBE output columns: name, type, kind, null?, ...
                    # We just need 'name' and 'type' (usually 1st and 2nd columns)
                    for _, row in desc_df.iterrows():
                        col_name = row['name']
                        dtype = row['type']
                        col_str = f"{col_name}:{dtype}"
                        # Add hint for LLM if quoting is needed
                        if col_name != col_name.upper():
                            col_str += " (LOWERCASE: MUST QUOTE)"
                        cols.append(col_str)
                    result_str += f"Table {table_name} Schema: " + ", ".join(cols)
                else:
                    result_str += f"Table {table_name} Schema: [No columns found]"

                # 2. Fetch Sample Data
                sample_query = f"SELECT * FROM {database}.{schema}.{table_name} LIMIT 1"
                sample_df = self.execute_query(sample_query)
                if not sample_df.empty:
                    result_str += f"\nSample Data for {table_name}:\n{sample_df.to_markdown(index=False)}"
                else:
                    result_str += f"\nSample Data for {table_name}: [Empty Table]"
                
                return result_str

            except Exception as e:
                return f"Error fetching info for {table_name}: {str(e)}"

        # Run in parallel
        final_output = []
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future_to_table = {executor.submit(get_table_info, t): t for t in table_names}
            for future in concurrent.futures.as_completed(future_to_table):
                final_output.append(future.result())
        
        return "\n\n".join(final_output)

    def close(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
