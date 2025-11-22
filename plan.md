# Agentic Text-to-SQL Plan for Snowflake

## 1. Objective
Develop an enhanced "Datalake Agent" that empowers users to query their Snowflake data lake using natural language. The system will use a hierarchical reasoning framework to efficiently navigate large schemas, optimized with parallel metadata retrieval, and accessible via a modern Streamlit UI.

## 2. Architecture Overview
The solution is based on the "Agentic NL2SQL" methodology (Hierarchical Discovery) but enhanced for performance and user experience.

### A. Connectivity Layer
- **Snowflake Connector**: Uses `snowflake-connector-python`.
- **Authentication**: Secure handling of credentials (User/Pass/TOTP).
- **Parallel Execution**: Optimized metadata fetching (batching/parallel queries) to speed up schema discovery.

### B. Agentic Core (The Brain)
- **Model**: GPT-4 (via OpenAI API).
- **Methodology**: **Hierarchical Refinement** (from *Agentic NL2SQL* paper).
    1.  **Broad Search**: Agent sees list of databases/schemas.
    2.  **Filtering**: Agent identifies relevant tables.
    3.  **Parallel Retrieval**: Agent requests schema details for *all* candidate tables in parallel (or single batch query).
    4.  **Generation**: Agent writes the SQL query.
- **Tools**:
    - `list_databases()` / `list_schemas()`
    - `list_tables(schema)`
    - `get_table_details(table_names=[])`: **Enhanced** for batch retrieval.
    - `execute_sql(query)`

### C. User Interface (Frontend)
- **Framework**: **Streamlit**.
- **Features**:
    - **Chat Interface**: Natural language conversation history.
    - **SQL Preview**: View the generated SQL before/after execution.
    - **Data Grid**: Interactive table to explore results.
    - **Modern Aesthetics**: Clean design, clear loading states ("Thinking..."), and error handling.

## 3. Implementation Steps
1.  **Setup**: Configure OpenAI and Snowflake connections.
2.  **Snowflake Client**: Implement optimized metadata fetchers.
3.  **Agent Logic**: Implement the ReAct loop with hierarchical discovery.
4.  **Frontend**: Build the Streamlit app (`app.py`) to connect to the Agent.
5.  **Testing**: Verify end-to-end flow from UI to Snowflake.

## 4. Future Enhancements
- **Visualization**: Auto-plotting charts in Streamlit based on result data.