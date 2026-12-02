"""Local product price assistant powered by Ollama tool calling."""

import json
from pathlib import Path
from typing import Any, Mapping

import ollama
from ollama import RequestError, ResponseError


# Keep the model and product database local to this project.
MODEL = "qwen2.5:3b"
PRODUCTS_FILE = Path(__file__).with_name("products.json")
MAX_TOOL_ROUNDS = 5


# Ollama passes this schema to the model so it can request the Python function.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_product_price",
            "description": "Look up a product's price in the local product database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {
                        "type": "string",
                        "description": "The product name, such as Laptop or Mouse.",
                    }
                },
                "required": ["product_name"],
            },
        },
    }
]


def lookup_product_price(product_name: str) -> dict[str, Any]:
    """Look up a product by name in products.json and return its price."""
    try:
        with PRODUCTS_FILE.open("r", encoding="utf-8") as file:
            products = json.load(file)
    except FileNotFoundError:
        return {"error": f"Product database not found: {PRODUCTS_FILE.name}"}
    except json.JSONDecodeError:
        return {"error": f"{PRODUCTS_FILE.name} contains invalid JSON."}
    except OSError as error:
        return {"error": f"Could not read the product database: {error}"}

    if not isinstance(products, list):
        return {"error": "The product database must contain a JSON list."}

    requested_name = product_name.strip().casefold()
    for product in products:
        if not isinstance(product, dict):
            continue
        if str(product.get("name", "")).strip().casefold() == requested_name:
            if not all(key in product for key in ("name", "price", "currency")):
                return {"error": f"The database entry for {product_name!r} is incomplete."}
            return {
                "found": True,
                "name": product["name"],
                "price": product["price"],
                "currency": product["currency"],
            }

    available_products = [
        str(product["name"])
        for product in products
        if isinstance(product, dict) and "name" in product
    ]
    return {
        "found": False,
        "message": f"{product_name!r} was not found in the product database.",
        "available_products": available_products,
    }


def _tool_arguments(arguments: Any) -> dict[str, Any]:
    """Parse and validate arguments returned by the model."""
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError as error:
            raise ValueError("The model returned invalid JSON tool arguments.") from error

    if not isinstance(arguments, Mapping):
        raise ValueError("Tool arguments must be a JSON object.")
    if set(arguments) != {"product_name"}:
        raise ValueError("Tool arguments must contain only 'product_name'.")

    product_name = arguments["product_name"]
    if not isinstance(product_name, str) or not product_name.strip():
        raise ValueError("'product_name' must be a non-empty string.")
    return {"product_name": product_name}


def ask_assistant(question: str) -> str:
    """Run the Ollama chat/tool loop and return the model's final answer."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful product price assistant. When the user asks "
                "about a product or its price, call lookup_product_price rather "
                "than guessing. Use only the function result for prices. If a "
                "product is not found, explain that and mention the available "
                "products. After receiving tool results, answer the user "
                "naturally and clearly."
            ),
        },
        {"role": "user", "content": question},
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS)
        assistant_message = response.message
        tool_calls = assistant_message.tool_calls or []

        # A normal assistant reply with no tool calls is the end of the loop.
        if not tool_calls:
            answer = (assistant_message.content or "").strip()
            if not answer:
                raise RuntimeError("Ollama returned neither a tool call nor an answer.")
            return answer

        # Preserve the assistant's tool-call message in the conversation, then
        # execute each requested function and append its result as a tool message.
        messages.append(assistant_message)
        for tool_call in tool_calls:
            function = tool_call.function
            if function.name != "lookup_product_price":
                raise ValueError(f"Unexpected tool call: {function.name!r}")

            arguments = _tool_arguments(function.arguments)
            result = lookup_product_price(arguments["product_name"])
            messages.append(
                {
                    "role": "tool",
                    "name": function.name,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    raise RuntimeError(
        f"The assistant exceeded the limit of {MAX_TOOL_ROUNDS} tool-use rounds."
    )


def main() -> None:
    """Read the user's question and print the local model's answer."""
    question = input("Ask about a product price: ").strip()
    if not question:
        print("Please enter a question.")
        return

    try:
        answer = ask_assistant(question)
    except ResponseError as error:
        if error.status_code == 404:
            print(
                f"Model '{MODEL}' was not found by Ollama. "
                f"Download it with: ollama pull {MODEL}"
            )
        else:
            print(f"Ollama returned an API error: {error}")
        return
    except (RequestError, ConnectionError) as error:
        print(
            "Could not connect to Ollama. Make sure Ollama is installed and "
            f"running, then try again. Details: {error}"
        )
        return
    except (ValueError, RuntimeError) as error:
        print(f"Could not complete the assistant request: {error}")
        return

    print(f"\nAssistant: {answer}")


if __name__ == "__main__":
    main()
