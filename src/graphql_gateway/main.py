from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter
from src.graphql_gateway.schema import schema
from src.graphql_gateway.context import get_context
from src.shared.observability.telemetry import setup_telemetry
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GraphQL Gateway",
    description="Federated GraphQL API for Core Education Platform",
    version="1.0.0"
)

# Set up tracing and metrics for the gateway
setup_telemetry("graphql_gateway", app)

graphql_app = GraphQLRouter(schema, context_getter=get_context)
app.include_router(graphql_app, prefix="/graphql")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "graphql_gateway"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
