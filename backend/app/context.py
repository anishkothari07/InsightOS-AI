import contextvars

tenant_context = contextvars.ContextVar("tenant_id", default=None)
user_context = contextvars.ContextVar("user_role", default=None)
