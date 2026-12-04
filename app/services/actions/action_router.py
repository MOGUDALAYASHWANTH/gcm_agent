from typing import Callable, Any


ActionHandler = Callable[[dict[str, Any]], dict[str, Any]]


def dispatch_action(
    action: str,
    payload: dict[str, Any],
    registry: dict[str, ActionHandler],
) -> dict[str, Any]:
    """
    Dispatch an action to its registered handler.

    The router does not decide what the user means.
    The conversation/intelligence layer selects the action.
    """

    if not isinstance(action, str) or not action.strip():
        raise ValueError("Action must be a non-empty string")

    if not isinstance(payload, dict):
        raise ValueError("Action payload must be a dictionary")

    handler = registry.get(action)

    if handler is None:
        return {
            "status": "action_not_supported",
            "action": action,
            "message": "This request is not supported yet.",
        }

    result = handler(payload)

    if not isinstance(result, dict):
        raise TypeError(
            f"Handler for '{action}' must return a dictionary"
        )

    return result