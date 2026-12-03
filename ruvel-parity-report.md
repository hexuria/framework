# Ruvel: Laravel parity and HTTP benchmark

## Scope

Snapshot: 2026-12-03 UTC. Source references are relative to the repository named in the column. The parity target is **Laravel PHP application workflows**, not running PHP applications or reproducing PHP's dynamic APIs in Rust. “Present” means the core workflow works, not that every PHP behavior matches. “Partial” means a working subset; “missing” includes empty stubs. This is a source and test inventory, not a claim that all referenced Laravel Rust features were exercised.

| Project | Version / source |
|---|---|
| Ruvel | `0.19.1`, [`07f245d985645942c196e669962ede5101b2b42a`](https://github.com/ruvel-rs/framework/tree/07f245d985645942c196e669962ede5101b2b42a) (`main`) |
| Laravel for Rust | `0.1.5`, [`8e5cd9b7918d1bc53e1bda85065f3d4a66903118`](https://github.com/laravel/rust-framework/tree/8e5cd9b7918d1bc53e1bda85065f3d4a66903118) (`0.x`) |
| ntex | crates.io `4.12.0` (latest stable at measurement), [`ed233d9b2be20c22e02f4671e856b3b564d9b448`](https://github.com/ntex-rs/ntex/tree/ed233d9b2be20c22e02f4671e856b3b564d9b448) (tag `ntex-v4.12.0`); performance comparison only |

## Feature map

| Laravel PHP workflow | Ruvel status and source | What Laravel for Rust does and where |
|---|---|---|
| Routing, groups, constraints, redirects, URL generation, binding | **Partial.** `src/routing/router.rs`, `tree.rs`, `route_registrar.rs`: verbs, static and parameter matching, names, constraints, domain/group registration and 405; no named/signed URL generation, model binding, or custom fallback. `src/routing/redirector.rs` is empty. | `crates/http/src/routing/{router,table,dispatch,url,signed,model,redirect}.rs`: compiles a route table with URL generation, signed URLs, model bindings, redirects, and fallback registration; `src/model/route.rs` connects the ORM to binding. |
| Middleware and HTTP kernel | **Partial.** `src/http/{kernel,middleware}.rs`, `src/routing/pipeline.rs`, `src/foundation/configuration/middleware.rs`: global/route onion chains, aliases, groups and removal; no Laravel-style parameterized alias strings or terminate hooks. | `crates/http/src/http/middleware/pipeline.rs`, `crates/http/src/routing/middleware.rs`, `src/foundation/kernel.rs`: groups, ordering and built-ins; typed middleware and function middleware (`macros/http/src/middleware.rs`) rather than requiring PHP-style strings. |
| Controllers, resources, service injection | **Partial.** `src/http/controller.rs`, `src/routing/pending_resource_registrar.rs`: resource controller method trait/registration; handlers take a request, not injected services. | `crates/http/src/routing/{router,handler,resource}.rs`, `macros/http/src/resource.rs`, `crates/core/src/container/mod.rs`: handlers can be functions or methods using typed extractors and `Inject<T>`; resource registration and JSON resource serialization are separate. |
| Requests, responses, errors | **Partial.** `src/http/{request,response}.rs`: JSON/form/query key lookups and conversions, status/headers/body; not full parsed inputs, multipart, uploads, or a configurable error-rendering stack. | `crates/http/src/http/` (including `input.rs`), `crates/http/src/errors/`, `src/errors.rs`: extractors, decoded inputs, file handling, streaming responses, content negotiation and error rendering. |
| Container, service providers, lifecycle | **Present, with gaps.** `src/container/mod.rs`, `src/support/service_provider.rs`, `src/foundation/application.rs`: typed/keyed binding, singleton, instance, aliases, resolution callbacks and register/boot. No async handler injection or isolated per-request context. | `src/foundation/{provider,boot}.rs`, `src/container/registrar.rs`, `crates/core/src/{container,context}/`: providers configure defaults, register against final config, then asynchronously boot; lazy async factories, discovery and typed `Inject<T>`; context scoped to async work. |
| Configuration and environment | **Partial.** `src/config/mod.rs` has only name/debug defaults; builder configures routing/middleware but does not load `.env` or typed sections. | `crates/core/src/config/{env,dotenv,section,mod}.rs`, `macros/core/src/section.rs`: typed sections, deployment settings, test environment overrides, and provider/application precedence. |
| Database, query builder and Eloquent | **Partial.** `src/database/{connection,database_manager,query}.rs`, `src/database/eloquent/model.rs`: SQLx SQLite/MySQL/MariaDB, named connections, small query builder, CRUD/find/count; no PostgreSQL, relationship loading, factories or full transaction/unit-of-work APIs. | `crates/database/src/db.rs`, `crates/database/src/db/{query,builder,pools}.rs`, `crates/database/src/model/`, `macros/{database,model}/src/`: driver-gated named lazy pools, bound SQL, transactions/after-commit, typed models, relationships/eager loading, factories and lifecycle hooks. |
| Schema, migrations and seeding | **Missing.** The `src/database/` inventory has queries/models but no migration or schema lifecycle. | `crates/database/src/db/{migrations.rs,migrations/,schema.rs}`, `macros/database/src/{migrations,schema,seeder}.rs`, `src/db/{commands,seed}.rs`: registered/embedded migrations, schema DSL, seeders, schema dump and refresh. Migrations are forward-only here, unlike PHP Laravel's `down` workflow. |
| Validation and form requests | **Missing.** `src/http/request.rs` conversion helpers do not validate or provide field-level errors. | `crates/http/src/validation/{mod,request,typed,validation_error,responses}.rs`, `macros/{validation,http}/src/`, `src/validation/database.rs`: rule evaluation, typed/form requests, normalized validation errors, and database-backed rules. |
| Sessions, cookies and CSRF | **Missing.** Raw HTTP headers are available; no lifecycle/store, encryption/signing, or CSRF middleware. | `crates/http/src/session/{store,drivers,middleware,forgery,redis}.rs`, `src/session/database.rs`, `crates/http/src/cookie/`, `crates/core/src/crypt/`: session middleware and drivers, flash state, cookie protection and CSRF checks. |
| Authentication, authorization, password flows | **Missing.** Middleware provides an extension point, not first-party guards, policies or login flows. | `crates/http/src/auth/{guard,middleware,policy,pages}.rs`, `src/auth/{mod,passwords,verification}.rs`, `macros/http/src/{authenticatable,policy}.rs`: guards, policy checks, password reset and verification. |
| Events and listeners | **Missing.** `src/events/mod.rs` only re-exports an empty provider; `with_events` in `src/foundation/configuration/application_builder.rs` panics. | `crates/events/src/event/{mod,fake}.rs`, `macros/queue/src/{event,listener}.rs`, `src/event.rs`: typed dispatch/listeners, background/queued listeners, transaction timing and fakes. |
| Cache, atomic locks and rate limits | **Missing.** No cache repository or drivers. | `crates/cache/src/{cache,rate_limit}.rs`, `crates/cache/src/cache/`, `src/cache/{mod,database}.rs`: named repositories, multiple backends, locking, and rate limits with shared driver semantics. |
| Queues and workers | **Missing.** No job dispatch, persistence or worker lifecycle. | `crates/queue/src/queue/{driver,worker,dispatch,database,redis,sqs,chain,batch,fake}.rs`, `macros/queue/src/job.rs`: typed serialized jobs, drivers, retry/timeout/delay, batches/chains, worker operations and fakes. |
| Mail and notifications | **Missing.** No composition/transport/channel APIs. | `crates/notifications/src/mail/{message,transport,drivers,fake}.rs`, `crates/notifications/src/notification.rs`, `src/{mail,notification}.rs`: mail composition/transports, channel notifications and test fakes. |
| Artisan-style CLI | **Missing.** `src/console/kernel.rs` is empty; `with_commands` panics. | `src/foundation/{console,commands}.rs`, `crates/console/src/console/`, `macros/core/src/command.rs`: command registration, CLI dispatch, arguments, prompts and terminal output. Laravel CLI scaffolding is separate from this framework repository. |
| Scheduling | **Missing.** `src/foundation/scheduler.rs` is an empty type; `with_scheduler` panics. | `crates/schedule/src/schedule/{mod,task,frequencies,commands}.rs`, `src/schedule.rs`: schedule tasks, frequencies/timezones, run/work/list commands, overlap prevention, and hooks; cache locks enable one-runner behavior. |
| Broadcasting and WebSockets | **Missing.** Routing's `channels` callback is registration wiring, not a broadcast driver, channel authorization, or WebSocket service. | `crates/events/src/broadcast.rs`, `crates/events/src/broadcast/reverb.rs`, `crates/http/src/broadcast/channels.rs`, `crates/reverb/src/lib.rs`: broadcasts, authorized channels, queued dispatch, and Reverb integration. |
| Blade, views, assets | **Missing.** No renderer/view registry. | `crates/http/src/view/{engine,finder,jinja}.rs`, `src/{view,inertia}.rs`: pluggable view engines and default MiniJinja, Inertia integration and asset support. **Not Blade syntax compatibility.** |
| Testing helpers and fakes | **Partial.** `tests/{router_dispatch_test,resource_controller_test,eloquent_model_test}.rs` cover real paths, but no app-facing test client, database refresh or fake drivers. | `src/testing/{request,response,console,database,queue}.rs`, `macros/core/src/testing.rs`: in-process requests, assertions, fixtures, database refresh, and subsystem fakes; other driver fakes live next to their implementation. |
| Filesystem, HTTP client and logging | **Partial.** `src/support/base_service_providers.rs` has a logging provider stub; no first-party disk or HTTP client abstraction. | `crates/http/src/storage/`, `crates/client/src/`, `src/foundation/logging.rs`: named disks, HTTP client/retries/fakes, and configurable logging. |

## Recommended order of work

1. **Make the HTTP foundation dependable.** Keep Ruvel's static-route fast path, prebuilt middleware and custom HTTP/1.1 path. Add an in-process test client using the same production kernel, a typed error/response contract, and a per-app/request context. Borrow typed environment sections and the provider precedence from Laravel Rust; resolve services only when requested, not on every handler. Gate on an HTTP conformance and load suite, including malformed inputs, keep-alive and graceful shutdown. Existing baseline failures are noted below.
2. **Ship the CRUD workflow.** Add named URL generation/fallback, typed route binding and handler injection; build validation rules, error bags and typed requests over one input abstraction. Extend current SQLx adapters with bound queries, transactions, migrations, seeding and model relationships. Borrow Laravel Rust's driver-gated architecture and typed query/model APIs rather than replacing Ruvel's existing public model trait wholesale. Decide explicitly whether parity requires reversible migrations; Laravel Rust's forward-only design is not a drop-in for PHP's rollback workflow.
3. **Ship a complete web-app workflow.** Add a driver-backed session store, encrypted/signed cookies, CSRF, auth guards, password hashing/reset/verification and policy middleware together. Adopt separate driver, middleware, and auth contracts as in Laravel Rust. Test session rotation, flash state, request isolation and expiry. Provide an engine-neutral view API and an escaped default engine; only promise Blade compatibility if there is an explicit syntax and escaping conformance suite.
4. **Ship reliable background work.** Build typed events, a file/database-backed cache with atomic locks, a command registry, and then a database-backed queue with durable reservations, retries, graceful shutdown, fakes and after-commit dispatch. Add Redis when those contracts stabilize. Build scheduling on commands, queues and cache locks, and test with a fake clock. Laravel Rust's crate and driver boundaries are useful; `after_commit` is a behavioral contract, not just an API name.
5. **Complete delivery and ecosystem features.** Add mail/notification channels, broadcasting with public/private/presence auth, storage and HTTP client fakes, scaffolding, and feature-gated drivers. Prioritize a real reference app (authenticated CRUD, notification job, schedule and live update) that exercises the same workflows on each run. Prefer explicitly tested conceptual parity over PHP source compatibility. Review licensing and API stability before copying code; Laravel Rust is still a pre-1.0 reference.

## Benchmarks

### Method

- Ubuntu 22.04.5 LTS, Linux `6.8.0-1060-aws`, x86_64 Intel Xeon Platinum 8259CL @ 2.50 GHz, eight visible vCPUs, 31 GiB RAM, no cgroup CPU quota. Rust `1.100.0`; Cargo release profile with each app's committed lockfile.
- Three native framework apps, served over HTTP/1.1 keep-alive on loopback, with no TLS, reverse proxy, application middleware, compression, or per-request logging configured. Laravel uses its normal application kernel without a web/API middleware group and with default template/Inertia features disabled; benchmarked request handling still includes the framework's built-in behavior. ntex uses its Tokio transport with default optional features disabled.
- Four pinned server CPUs (0–3), four pinned client CPUs (4–7); four Tokio runtime workers for Ruvel and Laravel, four ntex server workers. `wrk` 4.2.0 used four client threads and 64 connections. No HTTP pipelining. Each endpoint got a 2 s warmup and a 5 s timed run, three runs per framework, with framework order rotated per round and one server at a time. No other benchmark ran concurrently.
- `GET /plain` returns `Hello, World!`; `/json` serializes a one-field struct; `/users/12345` extracts and echoes a path parameter; `/db` reads one row by bound primary key from in-memory SQLite with one pooled connection, returning `42`. Before each server's measurements the harness asserts status 200, body, and MIME type on all four routes. The timed client rejects recorded socket errors, timeouts, and non-2xx/3xx responses.
- SQLite uses SQLx 0.8.6 in Ruvel and ntex and Laravel Rust's own query API backed by SQLx 0.9.1. All builds resolve Tokio 1.54.1. This is an end-to-end framework comparison, not a controlled ORM/driver test. JSON uses each framework's normal response path (Ruvel serializes through `serde_json`; Laravel and ntex use `Json`). Differences can reflect framework scope, response creation, transport, runtime scheduling and dependency versions, not just routing. Loopback shares host resources and does not establish a universal speed ranking.
- Results are medians across three runs, independently for req/s, wrk p50 and p99, and peak server RSS sampled every 250 ms from `/proc/<pid>/status` during each timed run. The p50/p99 columns are medians of run-level percentiles, not percentiles of a combined request population. RSS is process-resident memory including allocator caches; it is not live heap size.

### Reproduce

```sh
cargo build --locked --release --example parity_benchmark
cargo build --locked --release --manifest-path benchmarks/laravel/Cargo.toml
cargo build --locked --release --manifest-path benchmarks/ntex/Cargo.toml
python3 benchmarks/run.py --wrk /path/to/wrk \
    --ruvel target/release/examples/parity_benchmark \
    --laravel benchmarks/laravel/target/release/laravel-parity-benchmark \
    --ntex benchmarks/ntex/target/release/ntex-parity-benchmark
```

The runner saves raw `wrk` logs and the per-run CSV to `benchmarks/results/`; use CPU masks appropriate to the host. The measurements underlying the table are in `benchmarks/reference-results.csv`.

### Results

| Endpoint | Framework | Req/s | p50 (ms) | p99 (ms) | Peak RSS (MiB) |
|---|---|---:|---:|---:|---:|
| `/plain` | Ruvel | 409,464 | 0.146 | 0.441 | 7.2 |
| `/plain` | Laravel Rust | 167,470 | 0.376 | 0.680 | 20.0 |
| `/plain` | **ntex** | **465,678** | 0.129 | 0.181 | 10.5 |
| `/json` | Ruvel | 415,769 | 0.144 | 0.279 | 7.2 |
| `/json` | Laravel Rust | 166,999 | 0.377 | 0.677 | 20.4 |
| `/json` | **ntex** | **466,091** | 0.129 | 0.191 | 10.6 |
| `/users/12345` | Ruvel | 409,286 | 0.148 | 0.279 | 7.3 |
| `/users/12345` | Laravel Rust | 155,966 | 0.405 | 0.726 | 20.8 |
| `/users/12345` | **ntex** | **456,695** | 0.130 | 0.195 | 10.7 |
| `/db` | Ruvel | 15,043 | 4.240 | 5.500 | 7.7 |
| `/db` | **Laravel Rust** | **21,746** | 2.910 | 3.700 | 23.0 |
| `/db` | ntex | 11,324 | 5.490 | 7.520 | 11.0 |

**ntex led all three non-database endpoints**, with 12–14% higher median throughput than Ruvel. Ruvel was 2.44–2.62× as fast as Laravel Rust on those endpoints and used the least server RSS in all four workloads. **Laravel Rust led the SQLite endpoint**, about 45% above Ruvel and 92% above ntex, with the lowest measured tail latency on that workload. The throughput ranges did not overlap between frameworks on any endpoint across these three runs.

There was no single winner for every workload. Do not infer why Laravel Rust won SQLite from these results alone: a follow-up should equalize the driver version, compare connection acquisition and execution separately, and sweep pool size and concurrency. For parity work, keep the baseline fast path and add benchmarks with validation, auth/session middleware, and a production-style database before making deployment-level performance claims.

### Upstream Ruvel checks

The source snapshot has unrelated baseline failures; the benchmark does not alter framework code:

- `cargo test --locked`: 28 passed, one pre-existing test failed (`http::server::validate::tests::host_and_expect_header_policies`; expected `Err(BadRequest)`, got `Ok(())`). The separate integration run also found a pre-existing HTTP response status expectation failure in `test_tcp_listener_spec_compliance_and_error_responses` (expected 405, got 400).
- `cargo clippy --locked --all-targets -- -D warnings`: existing `match_like_matches_macro` in `src/database/eloquent/model.rs` and `module_inception` in `src/pipeline/mod.rs`.
- `cargo fmt --check`: existing formatting drift in `src/database/` and integration tests.
