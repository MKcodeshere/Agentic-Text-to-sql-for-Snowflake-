# Agentic Text-to-SQL for Snowflake ❄️

An intelligent, self-correcting agent that empowers users to query their Snowflake Data Lake using natural language. Built with **GPT-4**, **Streamlit**, and a **Hierarchical Discovery** engine.

## 🚀 Features

*   **Hierarchical Discovery**: Efficiently navigates 100+ databases by exploring `Database -> Schema -> Table` layers instead of dumping all metadata at once.
*   **Parallel "Peek" Optimization**: Fetches schema and sample data for multiple tables in parallel (using `DESCRIBE` + `LIMIT 1`), reducing discovery time from minutes to seconds.
*   **Self-Healing SQL**: Automatically catches SQL errors (like case sensitivity or invalid joins) and feeds them back to the LLM for self-correction.
*   **JSON/Variant Support**: Inspects sample data to correctly query semi-structured data (e.g., `PARSE_JSON(city):en`).
*   **Modern UI**: A clean Streamlit interface with chat history, SQL preview, and interactive data tables.

## 🛠️ Prerequisites

*   Python 3.8+
*   A Snowflake Account (User, Password, Account URL)
*   OpenAI API Key (GPT-4 access recommended)

## 📦 Installation

1.  **Clone the repository**:
    ```bash
    git clone <repository-url>
    cd AgenticText2sql
    ```

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## ⚙️ Configuration

1.  Create a `.env` file in the root directory (copy from `.env.example` if available):
    ```ini
    # Snowflake Credentials (Optional - can also enter in UI)
    SNOWFLAKE_USER=your_user
    SNOWFLAKE_PASSWORD=your_password
    SNOWFLAKE_ACCOUNT=your_account_identifier
    SNOWFLAKE_WAREHOUSE=COMPUTE_WH

    # OpenAI API Key (Required)
    OPENAI_API_KEY=sk-your-key-here
    ```

## 🏃‍♂️ Usage

1.  **Run the Streamlit App**:
    ```bash
    streamlit run app.py
    ```

2.  **Connect**:
    *   Enter your **MFA TOTP Code** in the sidebar (if MFA is enabled).
    *   Click **Connect**.

3.  **Query**:
    *   Type your question in the chat box (e.g., *"Show me the top 5 products by sales in the US"*).
    *   Watch the Agent think, generate SQL, and display results.

## 🏗️ Architecture

The system uses a **ReAct** loop with the following tools:
1.  `list_databases()` / `list_schemas()`: Broad exploration.
2.  `list_tables()`: Filtering relevant tables.
3.  `get_table_details()`: **Parallel Fetch** of Schema + Sample Data.
4.  `execute_query()`: Running the SQL.

## 🐛 Troubleshooting

*   **"SQL Execution Error"**: The agent usually fixes this automatically. If it persists, try rephrasing to be more specific about column names.
*   **Connection Failed**: Check your TOTP code; they expire quickly. Ensure your Snowflake account identifier is correct.
