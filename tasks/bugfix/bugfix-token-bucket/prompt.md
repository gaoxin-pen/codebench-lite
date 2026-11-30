Our API gateway uses `RateLimiter` from `limiter.py` (capacity 3, 1 token per second) and the limits behave erratically:

- A client that was idle for an hour can then send a burst of far more than 3 requests.
- A client that waits exactly long enough for one token (and has an otherwise empty bucket) is still rejected; a request that costs exactly the tokens available should be allowed.
- After a couple of requests, the bucket seems to be refilled again and again as if time were counted twice, so clients get far more than 1 request per second.
- In the test suite, two separate `RateLimiter` objects interfere with each other: a key used on one limiter is already throttled on the other.

Fix `limiter.py`. Keep the public API.
