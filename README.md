# AI Product Price Assistant

## Project introduction

This is a beginner-friendly terminal application that answers questions about
products using a local Ollama model. The model is `qwen2.5:3b`; it runs through
Ollama on your computer, so the program does not use the OpenAI API or require
paid API credits.

The model can request the Python `lookup_product_price()` tool. Python reads
product data from `products.json`, returns the result to the model, and the model
writes a final answer.

## Prerequisites

- Python 3.9 or later
- Ollama installed and running
- The `qwen2.5:3b` model downloaded locally
- A terminal opened in the project folder

To download the model if it is not already installed:

```bash
ollama pull qwen2.5:3b
```

Ollama normally starts its local service when the Ollama application is running.
The program connects to that local service; it does not send requests to a paid
OpenAI API.

## Installation

From the project directory, create and activate a virtual environment if you
have not already done so.

**Windows PowerShell**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS/Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the Python dependency:

```bash
python -m pip install -r requirements.txt
```

The `.env` file is not needed by this local-model application. If you already
have one, it is left untouched and is not read by `main.py`.

## How to run the project

With Ollama running and the virtual environment activated, use:

```bash
python main.py
```

Type a product question at the prompt. For example:

```text
Ask about a product price: How much does the Laptop cost?
```

## How the AI tool-calling loop works

1. `main.py` sends the user question and a system instruction to Ollama's
   `chat` API. It also supplies a function-tool schema for
   `lookup_product_price`.
2. The model decides whether it needs the product lookup tool. When it does, it
   returns a response whose `message.tool_calls` contains the requested
   function and its arguments.
3. Python validates the requested tool name and arguments.
4. Python executes `lookup_product_price(product_name)`. The function searches
   `products.json` by product name, without using keywords from the user's
   question to select the product.
5. Python appends the assistant tool-call message and a `role: "tool"` message
   containing the function result to the chat history.
6. The next Ollama chat request includes that updated history. The model reads
   the tool result and creates its final response.
7. `main.py` prints the final answer in the terminal.

The loop supports multiple tool calls and stops after a bounded number of
rounds. Missing products are returned as tool results so the model can explain
that the item is unavailable. Invalid arguments, unexpected tool names,
malformed product JSON, a missing model, and an unavailable Ollama service are
handled with clear error messages.

## Example input and output

**Input**

```text
How much does the Laptop cost?
```

**Example output** (the exact wording may vary)

```text
Assistant: The Laptop costs INR 65,000.
```

The local database includes Laptop, Smartphone, Headphones, Keyboard, and Mouse.
As another example, `What is the price of the Mouse?` should return its local
price. If a product name is not in the database, the assistant should say it
could not find that product and can list available products.

## Project structure

```text
nexlevr-tool-using-ai/
├── main.py           # Ollama assistant, local lookup tool, and chat loop
├── products.json     # Local product names, prices, and currencies
├── requirements.txt  # Ollama Python dependency
├── README.md         # Setup, usage, and tool-calling documentation
├── .env              # Existing local file; not read by this application
└── .gitignore        # Ignores .env, virtual environments, and Python caches
```
