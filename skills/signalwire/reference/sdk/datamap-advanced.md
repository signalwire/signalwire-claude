# DataMap Advanced Reference

Complete reference for advanced DataMap features including expressions, webhooks, array processing, and error handling.

## Import

```python
from signalwire import DataMap, create_simple_api_tool, create_expression_tool
from signalwire import FunctionResult
```

## Basic DataMap Review

DataMap allows you to create server-side SWAIG functions that execute without needing a local webhook handler. The basic pattern:

```python
data_map = (DataMap("function_name")
    .purpose("Description of the function")
    .parameter("param", "string", "Description", required=True)
    .webhook("GET", "https://api.example.com/data?q=${args.param}")
    .output(FunctionResult("Result: ${data}")))

agent.register_swaig_function(data_map.to_swaig_function())
```

## Expressions (Pattern-Based Responses)

Expressions allow you to create functions that respond based on pattern matching without making API calls. This is ideal for control commands or routing logic.

### expression()

Add a pattern-based response to the DataMap.

```python
def expression(
    self,
    test_value: str,
    pattern: Union[str, Pattern],
    output: FunctionResult,
    nomatch_output: Optional[FunctionResult] = None
) -> 'DataMap'
```

**Parameters:**
- `test_value` - Template string to test (e.g., `"${args.command}"`)
- `pattern` - Regex pattern to match against. Case-insensitive unless written as `/pattern/flags`. `nomatch-output` (`nomatch_output`) returns when the expression doesn't match; when omitted, the next expression is tried
- `output` - FunctionResult to return when pattern matches
- `nomatch_output` - Optional result when pattern doesn't match

**Example - Playback Control:**

```python
playback_control = (DataMap("control_playback")
    .purpose("Control audio playback - start or stop")
    .parameter("command", "string", "The command: 'start' or 'stop'", required=True)
    .parameter("filename", "string", "Audio file to play", required=False)

    # Match "start" commands
    .expression(
        "${args.command}",
        r"start.*",
        FunctionResult("Starting playback").add_action(
            "playback_bg", {"file": "${args.filename}"}
        )
    )

    # Match "stop" commands
    .expression(
        "${args.command}",
        r"stop.*",
        FunctionResult("Stopping playback").add_action(
            "stop_playback_bg", {}
        )
    )
)
```

**Example - Transfer Routing:**

```python
transfer_router = (DataMap("route_call")
    .purpose("Route the call to the appropriate department")
    .parameter("department", "string", "Department name", required=True)

    .expression(
        "${args.department}",
        r"sales|marketing",
        FunctionResult("Transferring to sales").add_action(
            "transfer", {"dest": "sip:sales@company.com"}
        )
    )

    .expression(
        "${args.department}",
        r"support|help|technical",
        FunctionResult("Transferring to support").add_action(
            "transfer", {"dest": "sip:support@company.com"}
        )
    )

    .expression(
        "${args.department}",
        r"billing|accounts|payment",
        FunctionResult("Transferring to billing").add_action(
            "transfer", {"dest": "sip:billing@company.com"}
        )
    )
)
```

## Webhooks

Only the first webhook that is called is used. Later webhooks are not called, even when the request fails or `error_keys` marks the response failed. The function then falls back to the top-level output: `.fallback_output(...)` in Python, `.fallbackOutput(...)` in TypeScript.

```python
search = (DataMap("search")
    .purpose("Search for information")
    .parameter("query", "string", "Search query", required=True)
    .webhook("GET", "https://api.primary.com/search?q=${args.query}")
    .output(FunctionResult("Found: ${results[0].title}"))
)
```

## Webhook Configuration

### webhook()

Add a webhook API call to the DataMap.

```python
def webhook(
    self,
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    form_param: Optional[str] = None,
    input_args_as_params: bool = False,
    require_args: Optional[List[str]] = None
) -> 'DataMap'
```

**Parameters:**
- `method` - `GET` or `POST` only. A body (including `params`, or `input_args_as_params`) forces `POST`
- `url` - API endpoint URL (supports `${args.param}` substitution)
- `headers` - Optional HTTP headers. Sent as written; values are not expanded
- `form_param` - Send JSON body as single form parameter
- `input_args_as_params` - Merge function arguments into params
- `require_args` - With a list, the webhook runs if any one listed argument is present. An empty list means the webhook is never used

### body()

Set the JSON request body. The platform has no `body` field, so this sets `params`, replacing any `params` already set. The platform sends `params` as the JSON body, not as URL query parameters, expanding templates first. A webhook with `params` is always a POST, whatever its method. Put query-string values for a GET in the URL.

```python
def body(self, data: Dict[str, Any]) -> 'DataMap'
```

**Example:**

```python
create_ticket = (DataMap("create_support_ticket")
    .purpose("Create a support ticket")
    .parameter("subject", "string", "Ticket subject", required=True)
    .parameter("description", "string", "Issue description", required=True)
    .parameter("priority", "string", "Priority level", enum=["low", "medium", "high"])

    .webhook("POST", "https://api.helpdesk.com/tickets",
             headers={"Authorization": "Bearer example-token"})
    .body({
        "subject": "${args.subject}",
        "description": "${args.description}",
        "priority": "${args.priority}",
        "source": "voice_agent"
    })
    .output(FunctionResult("Ticket created with ID: ${ticket_id}"))
)
```

### params()

Set the JSON request body, written as `params`. Same as `body()`.

```python
def params(self, data: Dict[str, Any]) -> 'DataMap'
```

## Array Processing with foreach

Process arrays from API responses using the foreach mechanism.

### foreach()

Configure array processing for webhook responses.

```python
def foreach(self, foreach_config: Dict[str, Any]) -> 'DataMap'
```

**Configuration keys:**
- `input_key` - Key in API response containing the array
- `output_key` - Name for the built string variable
- `max` - Maximum number of items to process (optional)
- `append` - Template string to append for each item (uses `${this.field}`)

**Example:**

```python
search_docs = (DataMap("search_documents")
    .purpose("Search documentation and return top results")
    .parameter("query", "string", "Search query", required=True)

    .webhook("POST", "https://api.docs.com/search",
             headers={"Authorization": "Bearer TOKEN"})
    .body({"query": "${args.query}", "limit": 5})

    .foreach({
        "input_key": "results",
        "output_key": "formatted_results",
        "max": 3,
        "append": "- ${this.title}: ${this.summary}\n"
    })

    .output(FunctionResult("Here's what I found:\n${formatted_results}"))
)
```

## Error Handling

### error_keys()

Specify JSON keys that indicate an error response.

```python
def error_keys(self, keys: List[str]) -> 'DataMap'
```

When any of these keys are present in the API response, the webhook is considered failed.

**Example:**

```python
api_call = (DataMap("get_user")
    .purpose("Get user information")
    .parameter("user_id", "string", "User ID", required=True)

    .webhook("GET", "https://api.example.com/users/${args.user_id}")
    .error_keys(["error", "error_message", "errors"])
    .output(FunctionResult("User: ${name}, Email: ${email}"))

    .fallback_output(FunctionResult("Unable to find user information"))
)
```

### global_error_keys()

Set error keys that apply to all webhooks in the DataMap.

```python
def global_error_keys(self, keys: List[str]) -> 'DataMap'
```

## Post-Webhook Expressions

You can add conditional logic that runs after a webhook completes.

### webhook_expressions()

Add expressions that run after the most recent webhook.

```python
def webhook_expressions(self, expressions: List[Dict[str, Any]]) -> 'DataMap'
```

**Example:**

```python
check_inventory = (DataMap("check_stock")
    .purpose("Check product availability")
    .parameter("product_id", "string", "Product ID", required=True)

    .webhook("GET", "https://api.store.com/inventory/${args.product_id}")
    .webhook_expressions([
        {
            "string": "${quantity}",
            "pattern": "^0$",
            "output": {"response": "Sorry, this product is out of stock"}
        },
        {
            "string": "${quantity}",
            "pattern": "^[1-9]$",
            "output": {"response": "Limited stock available: ${quantity} units"}
        }
    ])
    .output(FunctionResult("In stock: ${quantity} units available"))
)
```

## Helper Functions

### create_simple_api_tool()

Create a simple API tool with minimal configuration. `body` is set as the webhook's `params`. An empty dictionary is left out.

```python
from signalwire import create_simple_api_tool

weather_tool = create_simple_api_tool(
    name="get_weather",
    url="https://api.weather.com/current?q=${args.city}&key=API_KEY",
    response_template="Weather in ${input.args.city}: ${condition}, ${temp}°F",
    parameters={
        "city": {
            "type": "string",
            "description": "City name",
            "required": True
        }
    }
)

agent.register_swaig_function(weather_tool.to_swaig_function())
```

### create_expression_tool()

Create an expression-based tool for pattern matching.

```python
from signalwire import create_expression_tool

control_tool = create_expression_tool(
    name="volume_control",
    patterns={
        "${args.command}": ("up|increase|louder", FunctionResult("Volume increased")),
        "${args.command}": ("down|decrease|quieter", FunctionResult("Volume decreased")),
        "${args.command}": ("mute|silent", FunctionResult("Audio muted"))
    },
    parameters={
        "command": {
            "type": "string",
            "description": "Volume command",
            "required": True
        }
    }
)

agent.register_swaig_function(control_tool.to_swaig_function())
```

## Variable Substitution

What a template reads depends on where it is:

| Pattern | Description |
|---------|-------------|
| `${args.param}` | Function argument in a URL, body, top-level expression, or fallback output |
| `${field}` | Response field at the root (a webhook's output, expressions, and foreach) |
| `${nested.field}` | Nested response field from the root (a webhook's output, expressions, and foreach) |
| `${array[0].field}` | Element of a JSON array response (a webhook's output, expressions, and foreach) |
| `${input.args.x}` | Argument in a webhook's output, expressions, and foreach (`${args.x}` expands to nothing there) |
| `${this.field}` | Current item in foreach loop |
| `${formatted_results}` | Output from foreach processing |

Headers are sent as written.

## Complete Complex Example

```python
#!/usr/bin/env python3
from signalwire import AgentBase, DataMap
from signalwire import FunctionResult


class DataMapDemoAgent(AgentBase):
    def __init__(self):
        super().__init__(name="datamap-demo", port=3000)

        self.add_language("English", "en-US", "rime.spore")
        self.prompt_add_section("Role", "You are a helpful assistant with access to various tools.")

        # Register DataMap functions
        self._register_datamap_functions()

    def _register_datamap_functions(self):
        # Expression-based playback control
        playback = (DataMap("control_audio")
            .purpose("Control background audio playback")
            .parameter("action", "string", "Action: start, stop, or pause", required=True)
            .parameter("file_url", "string", "Audio file URL for start action")
            .expression("${args.action}", r"start",
                FunctionResult("Starting audio").add_action("playback_bg", {"file": "${args.file_url}"}))
            .expression("${args.action}", r"stop|pause",
                FunctionResult("Stopping audio").add_action("stop_playback_bg", {})))

        # API call with error handling and fallback
        lookup = (DataMap("lookup_order")
            .purpose("Look up order status by order number")
            .parameter("order_number", "string", "The order number", required=True)
            .webhook("GET", "https://api.orders.com/v1/orders/${args.order_number}",
                     headers={"Authorization": "Bearer example-token"})
            .error_keys(["error", "not_found"])
            .output(FunctionResult(
                "Order ${input.args.order_number}: Status is ${status}. "
                "Shipped on ${ship_date}. "
                "Tracking: ${tracking_number}"
            ))
            .fallback_output(FunctionResult(
                "I couldn't find order ${args.order_number}. Please verify the number."
            )))

        # Array processing for search results
        search = (DataMap("search_products")
            .purpose("Search product catalog")
            .parameter("query", "string", "Search keywords", required=True)
            .webhook("GET", "https://api.store.com/products/search?q=${args.query}&limit=5")
            .foreach({
                "input_key": "products",
                "output_key": "product_list",
                "max": 3,
                "append": "- ${this.name} ($${this.price}): ${this.description}\n"
            })
            .output(FunctionResult("Found these products:\n${product_list}")))

        # Register all functions
        self.register_swaig_function(playback.to_swaig_function())
        self.register_swaig_function(lookup.to_swaig_function())
        self.register_swaig_function(search.to_swaig_function())


if __name__ == "__main__":
    agent = DataMapDemoAgent()
    agent.run()
```

## See Also

- [SWAIG Functions Reference](swaig-functions.md) - Function definition patterns
- [Function Result Reference](function-result.md) - FunctionResult actions
- [Common Patterns](../patterns/common-patterns.md) - Best practices
