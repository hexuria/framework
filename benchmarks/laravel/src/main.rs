use laravel::Application;
use laravel::axum::extract::Path;
use laravel::config::Env;
use laravel::db;
use laravel::http::Json;
use serde::Serialize;

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

async fn item() -> laravel::Result<String> {
    let id = 1_i64;
    let value = db::query!("SELECT value FROM items WHERE id = {id}")
        .scalar::<i64>()
        .await?
        .ok_or_else(|| laravel::abort_with(500, "missing benchmark item"))?;
    Ok(value.to_string())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let address = std::env::args().nth(1).ok_or("expected listen address")?;
    let app = Application::configure()
        .replace_env(Env::from_iter([
            ("APP_ENV", "production"),
            ("APP_DEBUG", "false"),
            ("DATABASE_URL", "sqlite::memory:"),
            ("DB_MAX_CONNECTIONS", "1"),
            ("LOG_LEVEL", "error"),
        ]))
        .with_env("APP_URL", format!("http://{address}"))
        .with_routing(|routing, _| {
            routing.routes(|route| {
                route.get("/plain", || async { "Hello, World!" });
                route.get("/json", || async {
                    Json(Message {
                        message: "Hello, World!",
                    })
                });
                route.get("/users/{id}", |Path(id): Path<String>| async { id });
                route.get("/db", item);
            });
        })
        .create();

    app.boot().await?;
    app.scope(async || -> laravel::Result<()> {
        db::query!("CREATE TABLE items (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
            .statement()
            .await?;
        db::query!("INSERT INTO items VALUES (1, 42)")
            .insert()
            .await?;
        Ok(())
    })
    .await?;

    app.serve(address).await?;
    Ok(())
}
