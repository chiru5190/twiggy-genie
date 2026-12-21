"""Opt-in live provider smoke test; may incur model API charges."""
from app.core.config import get_settings

def main() -> None:
    settings = get_settings()
    if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value():
        raise SystemExit("Set GEMINI_API_KEY in the ignored root .env; no API call was made.")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
    declaration = types.FunctionDeclaration(
        name="test_add", description="Add two integers for a harmless connection test.",
        parameters={"type":"OBJECT", "properties":{"a":{"type":"INTEGER"}, "b":{"type":"INTEGER"}},
                    "required":["a","b"]})
    result = client.models.generate_content(
        model=settings.gemini_model, contents="Call test_add with a=2 and b=3.",
        config=types.GenerateContentConfig(
            tools=[types.Tool(function_declarations=[declaration])],
            tool_config=types.ToolConfig(function_calling_config=types.FunctionCallingConfig(
                mode="ANY", allowed_function_names=["test_add"])),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)))
    if not result.function_calls or result.function_calls[0].name != "test_add":
        raise RuntimeError("Model did not return the expected tool call")
    args = result.function_calls[0].args
    if args != {"a": 2, "b": 3}:
        raise RuntimeError("Model tool arguments did not match")
    print("Function call succeeded; usage:", result.usage_metadata)
    chunks = [chunk.text for chunk in client.models.generate_content_stream(
        model=settings.gemini_model, contents="Respond with the word READY.") if chunk.text]
    if not chunks:
        raise RuntimeError("No streamed text received")
    print("Stream received:", "".join(chunks))

if __name__ == "__main__":
    main()
