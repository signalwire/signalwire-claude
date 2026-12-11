# Contexts and Steps Reference

The Contexts and Steps system provides an alternative to traditional prompt-based agents by allowing you to define structured workflows with sequential steps, completion criteria, and navigation rules.

## Import

```python
from signalwire import AgentBase, ContextBuilder, Context, Step, create_simple_context
```

## When to Use Contexts and Steps

Use Contexts and Steps when you need:

- **Sequential workflows** - Step-by-step processes like surveys, intake forms, or guided troubleshooting
- **Controlled navigation** - Restrict which steps/contexts the AI can move to
- **Step-specific prompts** - Different instructions at each stage
- **Function restrictions** - Limit which functions are available at each step
- **Completion criteria** - Define when a step is considered complete

## Core Concepts

### Context
A context is a container for related steps. Think of it as a "mode" or "phase" of the conversation.

### Step
A step is a specific point within a context with its own prompt, completion criteria, and available functions.

### ContextBuilder
The builder class that manages all contexts and validates the configuration.

## Basic Usage

### Single Context (Simple Workflow)

For simple sequential workflows, use a single "default" context:

```python
class SurveyAgent(AgentBase):
    def __init__(self):
        super().__init__(name="survey")

        self.add_language("English", "en-US", "rime.spore")

        # Define contexts instead of using prompt_add_section
        self.define_contexts()

    def define_contexts(self):
        ctx = self.contexts.add_context("default")

        # Step 1: Introduction
        intro = ctx.add_step("introduction")
        intro.set_text("Welcome the user and explain that you'll be asking a few questions.")
        intro.set_step_criteria("User acknowledges they're ready to begin")
        intro.set_valid_steps(["next"])  # Can only go to next step

        # Step 2: Name collection
        name = ctx.add_step("get_name")
        name.set_text("Ask the user for their full name.")
        name.set_step_criteria("User provides their name")
        name.set_functions(["record_name"])  # Only this function available
        name.set_valid_steps(["next"])

        # Step 3: Email collection
        email = ctx.add_step("get_email")
        email.set_text("Ask the user for their email address. Confirm the spelling.")
        email.set_step_criteria("User confirms their email address")
        email.set_functions(["record_email"])
        email.set_valid_steps(["next"])

        # Step 4: Completion
        complete = ctx.add_step("complete")
        complete.set_text("Thank the user and summarize the information collected.")
        complete.set_functions([])  # No user tools at this step
```

### Multiple Contexts (Complex Workflows)

For complex workflows with different modes:

```python
class SupportAgent(AgentBase):
    def __init__(self):
        super().__init__(name="support")

        self.add_language("English", "en-US", "rime.spore")
        self.define_contexts()

    def define_contexts(self):
        # Main context - triage incoming issues
        main = self.contexts.add_context("main")
        main.set_valid_contexts(["technical", "billing", "general"])

        triage = main.add_step("triage")
        triage.set_text("Greet the user and determine the type of support they need.")
        triage.set_step_criteria("User's issue category is identified")
        triage.set_valid_contexts(["technical", "billing", "general"])

        # Technical support context
        tech = self.contexts.add_context("technical")
        tech.set_system_prompt("You are a technical support specialist.")
        tech.set_valid_contexts(["main"])

        tech_gather = tech.add_step("gather_info")
        tech_gather.set_text("Gather technical details about the issue.")
        tech_gather.set_functions(["run_diagnostic", "check_system_status"])
        tech_gather.set_valid_steps(["next"])
        tech_gather.set_valid_contexts(["main"])

        tech_resolve = tech.add_step("resolve")
        tech_resolve.set_text("Provide technical resolution steps.")
        tech_resolve.set_functions(["create_ticket", "transfer_to_engineer"])
        tech_resolve.set_valid_contexts(["main"])

        # Billing context
        billing = self.contexts.add_context("billing")
        billing.set_system_prompt("You are a billing specialist.")
        billing.set_valid_contexts(["main"])

        bill_verify = billing.add_step("verify")
        bill_verify.set_text("Verify the customer's account information.")
        bill_verify.set_functions(["lookup_account"])
        bill_verify.set_valid_steps(["next"])
        bill_verify.set_valid_contexts(["main"])

        bill_assist = billing.add_step("assist")
        bill_assist.set_text("Assist with billing inquiries.")
        bill_assist.set_functions(["get_balance", "process_payment", "issue_refund"])
        bill_assist.set_valid_contexts(["main"])

        # General inquiries context
        general = self.contexts.add_context("general")
        general.set_valid_contexts(["main"])

        gen_help = general.add_step("help")
        gen_help.set_text("Answer general questions about our products and services.")
        gen_help.set_valid_contexts(["main"])
```

## Step Class Reference

### set_text()

Set the step's prompt text directly.

```python
step.set_text("Ask the user for their name and confirm the spelling.")
```

### add_section() / add_bullets()

Use POM-style sections for rich prompts (cannot mix with set_text).

```python
step.add_section("Task", "Collect the user's contact information.")
step.add_bullets("Requirements", [
    "Get full legal name",
    "Get email address",
    "Confirm all information"
])
```

### set_step_criteria()

Define when this step is considered complete. This guides the model. It is not a hard gate. Check anything that must be true in your code.

```python
step.set_step_criteria("User provides and confirms their email address")
```

### set_functions()

Restrict which functions are available in this step.

Set `functions` on every step. Pass `[]` (or `"none"`) when the step should have no user tools. Internal tools such as `next_step` and `gather_submit` remain. A step that omits the list keeps the previous step's tools.

When the model calls a tool this list doesn't offer, or one the agent doesn't have, the platform says nothing ran, which steps offer the tool, and which tools are available now. `set_unavailable_function_response(text)` replaces that text. It can use `${function}`, `${tools}`, and `${steps}`. To name a platform function such as `check_time` in this list under your own description, register it with `define_native_tool()`.

```python
# Specific functions only
step.set_functions(["save_name", "validate_email"])

# No user tools. Omitting this call keeps the previous step's tools.
step.set_functions([])
```

### set_history()

Control what the model still sees when this step is entered. The mode applies when the step's instructions are injected, before the next request to the model, and governs everything that came before. The same pass runs again before each gather question after the first, and when the step is entered again, so under `spoken`, `hide`, and `isolate` it then reaches this step's own earlier turns too. Nothing is deleted from the call log. `Context.set_history()` sets the default for every step. A step's `set_history()` overrides it. Anything other than these five modes raises `ValueError`.

| Mode | Earlier step instructions | Earlier tool calls and results | Earlier spoken turns |
|------|---------------------------|--------------------------------|----------------------|
| `keep` | Kept | Kept | Kept |
| `default` | Cleared | Kept | Kept |
| `spoken` | Cleared | Gone for the rest of the call | Kept |
| `hide` | Cleared | Gone for the rest of the call | Gone for the rest of the call |
| `isolate` | Cleared | Gone while in the step | Gone while in the step |

`default` is the behavior when unset. `spoken` keeps the caller's turns, the agent's replies, and `say` actions. An agent turn that spoke and also called a tool keeps its words. Tool prompts, injected messages, and a gather's preamble leave the context. `isolate` is like `hide` only while the agent is in the step. When the agent leaves it, the earlier dialogue comes back and this step's own turns stay. The earlier instructions stay cleared, and anything an earlier `hide` step hid stays hidden. Entering the step again isolates it again.

`hide`, `isolate`, and `spoken` keep the exchange that entered the step: the tool call whose action changed the step, its result, its notes, and its `say`, plus any caller words stored before the step was injected. A change from a `post_process` result runs after the model's reply, so the step keeps that call and everything stored from it on, the reply included. A change made with `next_step` keeps nothing. An end step, or a step with a reset, takes no history pass. A consolidation summary stays under `hide` and `spoken`. `isolate` hides it while the step lasts. Semantic gates judge the same turns the model sees.

```python
ctx.add_step("confirm").set_text("Read the order back.").set_history("isolate")
ctx.add_step("wrap").set_text("Thank the caller.").set_history("spoken")
```

### set_valid_steps()

Define which steps the model is offered a move to from this step. `valid_steps` has three states:

- Unset or null: the model can still advance to the next step in sequence. That is the same enum as `["next"]`, not every step.
- A non-empty list: only those step names.
- An empty list `[]`: deny-all. No step is valid, and `next_step` is removed. This takes effect when the step's tool list is rebuilt, so also set `functions` on that step.

These lists only constrain what the model is offered. A `change_step` action from a function, or a gather `completion_action`, can still jump to any existing step.

```python
# Only sequential navigation. Leaving set_valid_steps() unset is this same enum, ["next"], not every step.
step.set_valid_steps(["next"])

# Specific steps
step.set_valid_steps(["confirm", "retry", "cancel"])

# Deny-all. An empty list removes next_step.
step.set_valid_steps([])
```

### set_valid_contexts()

Define which contexts the model is offered a switch to from this step. This is not the same three-state model as `valid_steps`:

- Unset or null: `change_context` is not offered.
- A non-empty list: only those context names.
- An empty list `[]`: `change_context` is still offered.

These lists only constrain what the model is offered. A `change_context` action from a function can still switch to any existing context.

```python
step.set_valid_contexts(["billing", "technical"])
```

### Reset Behavior (Context Switching)

Configure what happens when switching from this step to a new context:

```python
step.set_reset_system_prompt("You are now in billing mode.")
step.set_reset_user_prompt("Let's discuss your billing question.")
step.set_reset_consolidate(True)  # Summarize previous conversation
step.set_reset_full_reset(True)   # Complete system prompt replacement
```

## Context Class Reference

### add_step()

Add a new step to the context.

```python
step = context.add_step("step_name")
```

### set_valid_contexts()

Define which contexts the model is offered when it switches into this context, until the current step's own `valid_contexts` apply. Each step's `valid_contexts` replaces this value when the step loads, so set `valid_contexts` on every step that should offer `change_context`. A `change_context` action from a function can still switch to any existing context.

```python
context.set_valid_contexts(["support", "sales", "main"])
```

### set_system_prompt()

Set a system prompt that applies when entering this context.

```python
context.set_system_prompt("You are a billing specialist helping with account questions.")
```

### add_system_section() / add_system_bullets()

Use POM-style sections for context system prompts.

```python
context.add_system_section("Role", "You are a technical support engineer.")
context.add_system_bullets("Expertise", [
    "Network troubleshooting",
    "Software configuration",
    "Hardware diagnostics"
])
```

### set_prompt() / add_section() / add_bullets()

Set the context's main prompt (separate from system_prompt).

```python
context.set_prompt("Help the user with their technical issue.")
# OR
context.add_section("Objective", "Resolve technical issues efficiently.")
```

### Context Entry Parameters

Configure behavior when entering this context:

```python
context.set_consolidate(True)      # Summarize conversation on entry
context.set_full_reset(True)       # Replace system prompt entirely
context.set_user_prompt("Let's continue with your billing question.")
context.set_isolated(True)         # On change_context, drop every entry except the base system prompt
```

### set_post_prompt()

Override the post-prompt for this context.

```python
context.set_post_prompt("Summarize the technical issue and resolution.")
```

### Context Fillers

Set phrases the AI says when entering/exiting contexts:

```python
context.set_enter_fillers({
    "en-US": ["Let me transfer you to billing...", "Connecting you to billing..."],
    "default": ["Transferring to billing..."]
})

context.set_exit_fillers({
    "en-US": ["Thank you for using billing support."],
    "default": ["Goodbye from billing."]
})

# Or add individually
context.add_enter_filler("en-US", ["Welcome to technical support..."])
context.add_exit_filler("es", ["Gracias por contactar soporte técnico."])
```

## ContextBuilder Reference

Access the ContextBuilder through `self.contexts`:

```python
class MyAgent(AgentBase):
    def define_contexts(self):
        # Add contexts
        ctx = self.contexts.add_context("default")

        # The builder validates automatically when generating SWML
```

### Validation Rules

The ContextBuilder enforces these rules:

1. **Single context must be named "default"** - If you have only one context, it must be named "default"
2. **Each context must have at least one step**
3. **valid_steps references must exist** - Steps referenced in `set_valid_steps()` must exist in the same context
4. **valid_contexts references must exist** - Contexts referenced in `set_valid_contexts()` must exist

## Helper Function

### create_simple_context()

Create a simple context without an agent:

```python
from signalwire import create_simple_context

context = create_simple_context("default")
step = context.add_step("greet")
step.set_text("Greet the user.")
```

## Complete Example

```python
#!/usr/bin/env python3
from signalwire import AgentBase
from signalwire import FunctionResult


class AppointmentScheduler(AgentBase):
    """Agent that schedules appointments using contexts and steps."""

    def __init__(self):
        super().__init__(name="appointment-scheduler", port=3000)

        self.add_language("English", "en-US", "rime.spore")
        self.define_contexts()

    def define_contexts(self):
        # Main scheduling context
        ctx = self.contexts.add_context("default")

        # Step 1: Greeting
        greeting = ctx.add_step("greeting")
        greeting.add_section("Task", "Welcome the caller and offer to help schedule an appointment.")
        greeting.set_step_criteria("Caller confirms they want to schedule an appointment")
        greeting.set_valid_steps(["next"])
        greeting.set_functions([])

        # Step 2: Get service type
        service = ctx.add_step("get_service")
        service.set_text(
            "Ask what type of appointment they need. "
            "Options are: consultation, follow-up, or new patient visit."
        )
        service.set_step_criteria("Caller specifies the appointment type")
        service.set_functions(["set_appointment_type"])
        service.set_valid_steps(["next", "greeting"])

        # Step 3: Get preferred date/time
        datetime_step = ctx.add_step("get_datetime")
        datetime_step.set_text(
            "Ask for their preferred date and time. "
            "Check availability using the check_availability function."
        )
        datetime_step.set_step_criteria("An available slot is selected")
        datetime_step.set_functions(["check_availability", "suggest_alternative"])
        datetime_step.set_valid_steps(["next", "get_service"])

        # Step 4: Get contact info
        contact = ctx.add_step("get_contact")
        contact.set_text(
            "Collect the caller's name and phone number for confirmation."
        )
        contact.set_step_criteria("Name and phone number are recorded")
        contact.set_functions(["save_contact_info"])
        contact.set_valid_steps(["next"])

        # Step 5: Confirm booking
        confirm = ctx.add_step("confirm")
        confirm.set_text(
            "Summarize the appointment details and ask for confirmation. "
            "If confirmed, book the appointment."
        )
        confirm.set_step_criteria("Appointment is confirmed or caller wants to modify")
        confirm.set_functions(["book_appointment", "send_confirmation"])
        confirm.set_valid_steps(["complete", "get_service", "get_datetime"])

        # Step 6: Complete
        complete = ctx.add_step("complete")
        complete.set_text(
            "Thank the caller and provide any final instructions. "
            "Remind them of the appointment time."
        )
        complete.set_functions([])

    @AgentBase.tool(
        name="set_appointment_type",
        description="Record the type of appointment requested",
        parameters={
            "type": {
                "type": "string",
                "description": "Appointment type",
                "enum": ["consultation", "follow-up", "new_patient"]
            }
        }
    )
    def set_appointment_type(self, args, raw_data):
        appt_type = args.get("type")
        return FunctionResult(f"Appointment type set to: {appt_type}").add_action(
            "set_global_data", {"appointment_type": appt_type}
        )

    @AgentBase.tool(
        name="check_availability",
        description="Check availability for a date and time",
        parameters={
            "date": {"type": "string", "description": "Requested date (YYYY-MM-DD)"},
            "time": {"type": "string", "description": "Requested time (HH:MM)"}
        }
    )
    def check_availability(self, args, raw_data):
        date = args.get("date")
        time = args.get("time")
        # In a real implementation, check against a calendar system
        return FunctionResult(f"The slot on {date} at {time} is available.")

    @AgentBase.tool(
        name="book_appointment",
        description="Book the confirmed appointment",
        parameters={}
    )
    def book_appointment(self, args, raw_data):
        return FunctionResult("Appointment has been booked successfully.")


if __name__ == "__main__":
    agent = AppointmentScheduler()
    agent.run()
```

## Best Practices

1. **Use meaningful step names** - Names should describe the step's purpose
2. **Define clear step criteria** - Be specific about what completes a step
3. **Restrict functions appropriately** - Only expose functions needed at each step
4. **Use valid_steps for flow control** - Constrain which steps the model is offered. A function `change_step` action can still jump.
5. **Consider using contexts for major mode changes** - Contexts are good for different "phases"
6. **Use fillers for smooth transitions** - Enter/exit fillers make context switches feel natural

## See Also

- [Agent Base Reference](agent-base.md) - Complete AgentBase documentation
- [SWAIG Functions Reference](swaig-functions.md) - Function definition patterns
- [Prefab Agents](prefabs.md) - Pre-built agents that use contexts
