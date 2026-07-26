import httpx
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

# Create a shared async client with connection pooling and timeouts
timeout = httpx.Timeout(10.0, connect=2.0)
limits = httpx.Limits(max_keepalive_connections=50, max_connections=100)

_client = httpx.AsyncClient(timeout=timeout, limits=limits)

def get_shared_client() -> httpx.AsyncClient:
    return _client

# Standardize retry behavior for all inter-service communication
retry_inter_service = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=5),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    reraise=True
)
