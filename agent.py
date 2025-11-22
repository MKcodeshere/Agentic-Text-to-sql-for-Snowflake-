import os
import json
from openai import OpenAI
from snowflake_client import SnowflakeClient

class DatalakeAgent:
    def __init__(self, snowflake_client: SnowflakeClient):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.snowflake = snowflake_client
        self.model = "gpt-4.1" # Or "gpt-4-turbo" or "gpt-4o"
        
        # Define tools
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "list_databases",
                    "description": "List all available databases.",
                    "parameters": {"type": "object", "properties": {}, "required": []}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_schemas",
                    "description": "List schemas in a specific database.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "database": {"type": "string", "description": "The name of the database."}
                        },
                        "required": ["database"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_tables",
                    "description": "List tables in a specific schema.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "database": {"type": "string", "description": "The name of the database."},
                            "schema": {"type": "string", "description": "The name of the schema."}
                        },
                        "required": ["database", "schema"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_table_details",
                    "description": "Get column details for a list of tables. Use this to understand the schema of multiple tables at once.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "database": {"type": "string", "description": "The name of the database."},
                            "schema": {"type": "string", "description": "The name of the schema."},
                            "table_names": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of table names to fetch details for."
                            }
                        },
                        "required": ["database", "schema", "table_names"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_query",
                    "description": "Execute a SQL query against the database.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "sql": {"type": "string", "description": "The SQL query to execute."}
                        },
                        "required": ["sql"]
                    }
                }
            }
        ]

    def run(self, user_query: str):
        """
        Runs the agent loop. Yields status updates and final result.
        """
        messages = [
            {"role": "system", "content": """You are an expert Datalake Agent. Your goal is to answer user questions by querying a Snowflake database.
            
            Follow this HIERARCHICAL DISCOVERY process:
            1. **Explore**: Start by listing databases and schemas to locate relevant data areas.
            2. **Filter**: List tables in the relevant schema.
            3. **Select & Fetch**: Identify the top 3-5 most relevant tables. Do NOT fetch details for all tables if there are many. Call `get_table_details` for these specific tables.
            4. **Inspect Samples & Schema**: 
               - **Case Sensitivity**: Snowflake is CASE-SENSITIVE. If you see lowercase column names (e.g., `category`), you **MUST** quote them in your SQL (e.g., `SELECT "category" ...`). If they are uppercase, you can leave them unquoted.
               - **JSON**: If you see JSON-like strings in the sample, query the specific fields (e.g., `column:key`).
            5. **Generate & Execute**: Write the correct Snowflake SQL query.
               - **Schema Qualification**: Always qualify tables with the schema you found (e.g., `DATABASE.SCHEMA.TABLE`). Do NOT invent schemas.
            
            Always explain your reasoning briefly before calling a tool.
            """},
            {"role": "user", "content": user_query}
        ]

        while True:
            # Call LLM
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tools,
                tool_choice="auto"
            )
            
            message = response.choices[0].message
            messages.append(message)

            if message.tool_calls:
                for tool_call in message.tool_calls:
                    func_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments)
                    
                    print(f"\n[Agent] Calling Tool: {func_name}\n[Agent] Args: {args}")
                    
                    yield {"type": "thought", "content": f"Calling tool: `{func_name}` with args: {args}"}
                    
                    # Execute tool
                    tool_result = self._execute_tool(func_name, args)
                    
                    # Check if tool_result is a generator (for execute_query which yields UI data)
                    if isinstance(tool_result, type((x for x in []))):
                        # It's a generator, iterate to get the side effects (UI updates) and the final return value
                        final_res = None
                        for item in tool_result:
                            if isinstance(item, dict) and item.get("type") == "sql_execution":
                                yield item
                            else:
                                # This assumes the last yielded item or return is the string for LLM
                                # Actually, generators don't return values easily in loop. 
                                # Let's refactor _execute_tool to NOT be a generator but just yield before returning?
                                # Python generators cannot return a value easily to the caller if iterated.
                                # Better approach: _execute_tool returns (result_string, ui_data_dict)
                                pass
                        # This is getting complex. Let's revert to a simpler pattern.
                        # We will yield the UI event inside _execute_tool, but we need to propagate it.
                        # Since _execute_tool is called inside the loop, we can just change _execute_tool to return a tuple.
                        pass
                    
                    # REFACTOR: Let's just handle the specific case for execute_query in the main loop
                    content_for_llm = ""
                    if func_name == "execute_query":
                        try:
                            df = self.snowflake.execute_query(args["sql"])
                            yield {"type": "sql_execution", "sql": args["sql"], "result": df, "status": "success"}
                            content_for_llm = df.to_markdown()
                        except Exception as e:
                            error_msg = f"SQL Execution Error: {str(e)}"
                            yield {"type": "sql_execution", "sql": args["sql"], "result": None, "status": "error", "error": error_msg}
                            content_for_llm = error_msg
                    else:
                        content_for_llm = self._execute_tool(func_name, args)

                    # Append result
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(content_for_llm)
                    })
            else:
                # Final answer
                yield {"type": "final", "content": message.content}
                break

    def _execute_tool(self, name, args):
        try:
            if name == "list_databases":
                return self.snowflake.list_databases()
            elif name == "list_schemas":
                return self.snowflake.list_schemas(args["database"])
            elif name == "list_tables":
                return self.snowflake.list_tables(args["database"], args["schema"])
            elif name == "get_table_details":
                return self.snowflake.get_table_details(args["database"], args["schema"], args["table_names"])
            # execute_query is handled in the main loop
            else:
                return "Error: Unknown tool."
        except Exception as e:
            return f"Tool execution error: {str(e)}"
