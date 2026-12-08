# ADR 0009: Security, entitlements and auditability

- Status: Accepted
- Date: 2026-12-07
- Workstreams: WS-06, WS-09, WS-10

## Context
Dashboards expose financial data, and prompts cannot be relied on to enforce access control. The first data
store (DuckDB or SQLite, ADR 0010) has no native row-level security, so the database alone cannot enforce
per-user access yet.

## Decision
**Authentication.** Users sign in through OIDC single sign-on. The FastAPI backend validates the token on
every HTTP request and WebSocket connection. Roles and groups come from token claims and map to
entitlements. During early development a single local user is allowed behind an explicit development flag.

**Entitlement policy.** Entitlements are a declarative, version-controlled policy that maps roles to:
- *row access*: which values of an entitlement key (for example portfolio) a role may see;
- *term access*: which measures and dimensions a role may use;
- *data recency*: for example delayed data for some roles.
The policy is failing closed: a table or term with no policy entry is denied.

**Enforcement.** Target model is **database plus compiler**:
- *Compiler (mandatory, today):* injects the row predicates from the policy into every compiled query and
  rejects terms the role may not use. All execution goes through the compiler; there is no raw SQL path.
- *Database (when available):* native row-level security or per-role views, with the user context passed
  through the connection or session. Defense in depth on top of the compiler.
- *Interim on DuckDB or SQLite:* the database layer is limited to a read-only connection. The database
  file must not be reachable by users other than through the backend, because direct access would bypass
  the compiler. **A multi-user production deployment requires moving to a database with native row-level
  security (for example PostgreSQL), and that is a go-live condition.**

**Cache and shared state.** Cache keys include the user's entitlement fingerprint, so one user's cached
results are never served to another.

**Vocabulary and the LLM.**
- The LLM tools (ADR 0007) and the language server (ADR 0014) return only terms the user is entitled to,
  so existence of restricted terms is not leaked.
- Value completion is filtered by the same row policy.
- No row-level data is sent to the LLM by default; the model receives vocabulary, the current spec and the
  user's request.

**Audit.** An append-only log records user, time, spec version, compiled SQL, parameters, policy version
and row count for every executed widget, plus every spec patch and its source (chat or control).

**Other controls.** Filter values are always parameters. Custom components (ADR 0006) are sandboxed and
reviewed. Delayed or restricted datasets are expressed as policy entries, not as prompt instructions.

## Alternatives considered
- Compiler only: works on any database, but a bug or a direct connection bypasses it; kept as the interim
  state, not the target.
- Database only: not possible on DuckDB or SQLite.

## Consequences
- Policy design (format, ownership, review process) is real work and sits in WS-06.
- Policy evaluation adds a step to every compile; it must be covered by negative tests (WS-07).
- The interim state is a known gap with a stated go-live condition.
