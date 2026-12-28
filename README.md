# Python Web Server

A small HTTP server built from scratch in Python using the built-in `socket` module. This is a hands-on learning project based on Ruslan Spivak's [Let's Build A Web Server](https://ruslanspivak.com/lsbaws-part1/) tutorial.

This README is also my learning note: it records the concepts I've used so far so I can come back and review them later.

## What I've learned so far

### 1. TCP sockets

A socket is an endpoint that programs use to communicate over a network. TCP provides a reliable byte stream between the client and the server.

The server setup uses these socket operations:

| Code | Purpose |
|---|---|
| `socket.socket(socket.AF_INET, socket.SOCK_STREAM)` | Create an IPv4 TCP socket. |
| `setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)` | Allow the local address to be reused when restarting the server. |
| `bind((HOST, PORT))` | Attach the socket to an IP address and port. |
| `listen(1)` | Start listening for incoming connections. The number is the requested pending-connection backlog, not a limit of one client over the server's lifetime. |
| `accept()` | Wait for a connection. It returns a new client socket and the client's address. |
| `recv(1024)` | Receive up to 1024 bytes from the client. It does not guarantee that the whole request arrives at once. |
| `sendall(data)` | Send all bytes in the response. |

The listening socket accepts connections. The new socket returned by `accept()` is used to communicate with that particular client.

### 2. Bytes and strings

Network data is received as bytes, not as a normal Python string.

```python
request_data = client_connection.recv(1024)  # bytes
request_text = request_data.decode("utf-8") # str
```

Use `.decode("utf-8")` to turn bytes into a string. Use `.encode("utf-8")` to turn text into bytes before sending it through the socket.

The `b` prefix creates a bytes literal:

```python
body = b"<h1>Hello</h1>"
```

### 3. Reading an HTTP request

A basic HTTP request starts with a request line, followed by headers and a blank line. The request line contains three parts:

```text
GET /hello HTTP/1.1
```

- `GET` is the HTTP method.
- `/hello` is the requested path.
- `HTTP/1.1` is the protocol version.

Python methods used to read it:

```python
request_lines = request_text.splitlines()
method, path, version = request_lines[0].split()
```

- `splitlines()` separates a string into lines.
- `split()` separates a line into parts using whitespace.
- `method, path, version = ...` unpacks the three parts into separate variables.

### 4. Building an HTTP response

A basic HTTP response has a status line, headers, a blank line, and a body:

```text
HTTP/1.1 200 OK\r\n
Content-Type: text/html; charset=utf-8\r\n
Content-Length: 14\r\n
Connection: close\r\n
\r\n
<h1>Hello</h1>
```

The blank line separates the headers from the body. HTTP/1.x uses `\r\n` as its line ending.

Headers currently used by this server:

- `Content-Type` tells the client that the body contains UTF-8 HTML.
- `Content-Length` is the body size in **bytes**. `len(body)` works here because `body` is already bytes.
- `Connection: close` tells the client that the connection will close after the response.
- `Allow` indicates which HTTP methods a resource supports. The server sends `Allow: GET` with a `405 Method Not Allowed` response.

The server currently uses these status codes:

- `200 OK`: The request was successfully handled.
- `400 Bad Request`: The request was malformed.
- `404 Not Found`: The requested route doesn't exist.
- `405 Method Not Allowed`: The route exists, but the requested HTTP method isn't supported.
- `408 Request Timeout`: The server did not receive more request data within the configured timeout.
- `413 Content Too Large`: The declared request body exceeds the server's maximum body size.
- `431 Request Header Fields Too Large`: The request headers exceed the server's maximum header size.
- `505 HTTP Version Not Supported`: The HTTP version is valid in format, but the server doesn't support it.

### 5. URL routing with a dictionary

The `routes` dictionary maps URL paths (keys) to HTML response bodies (values):

```python
routes = {
    "/": b"<h1>Welcome</h1>",
    "/hello": b"<h1>Hello</h1>",
    "/about": b"<h1>About Us</h1>",
}

body = routes.get(path)
```

`dict.get(key)` returns the value when the key exists. If the key is missing and no default is provided, it returns `None`. The server uses that result to choose between `200 OK` and `404 Not Found`.

### 6. Functions and return values

The code is split into functions so each part has one main responsibility:

| Function | Responsibility |
|---|---|
| `parse_request(request_data)` | Decode the request and return the method, path, and version from the request line. |
| `build_response(path, method)` | Check the route and method, build the HTTP status line and headers, and return response bytes. It can also build error responses using `status_code`. |
| `handle_client(client_connection)` | Receive the request, call the other functions, and send the response. |

A function is defined with `def` and runs when it is called. Parameters are the names in the function definition; arguments are the values passed when calling it.

`return` sends a value back to the caller and exits the function. It is different from `print()`, which only displays text.

`parse_request()` returns three values:

```python
return method, path, version

method, path, version = parse_request(request_data)
```

Python returns these together as a tuple, which can be unpacked into separate variables.

### 7. Context managers

The client socket is handled with:

```python
with client_connection:
    handle_client(client_connection)
```

The `with` statement closes the client socket when the block finishes, including when an exception occurs. A separate `client_connection.close()` is not needed in this block.

### 8. Handling empty requests

When a client connects but sends no data, `recv()` returns an empty bytes object (`b''`).

Use a condition to detect this:

```python
if not received_data:
    return
```

- `if not received_data` checks whether the received data is empty.
- `return` exits the current function immediately.
- This prevents the server from trying to parse an empty request.

This is an example of an **early return**, where a function exits before executing its remaining instructions.

The server closes the connection without sending a response when the client disconnects before sending any request data. If the client disconnects after sending only part of the headers or body, the server sends `400 Bad Request`. This behavior is handled by the receiving loop described in section 13.

The client socket is automatically closed by the `with` statement after the function finishes.

### 9. Handling malformed HTTP requests

A malformed request is a request that doesn't follow the expected format.

The server uses `try` and `except` to catch errors during request parsing.

```python
try:
    method, path, version = request_lines[0].split()
except (ValueError, IndexError, UnicodeDecodeError):
    return None
```

Python concepts:

- `try`: Executes code that might raise an exception.
- `except`: Handles an exception instead of allowing it to crash the program.
- `ValueError`: Raised when unpacking receives an unexpected number of values.
- `IndexError`: Raised when accessing an index that doesn't exist.
- `UnicodeDecodeError`: Raised when bytes cannot be decoded using UTF-8.
- `None`: Represents the absence of a valid parsed request.

The calling function checks whether parsing succeeded:

```python
parsed_request = parse_request(request_data)

if parsed_request is None:
    response = build_response(status_code=400)
    client_connection.sendall(response)
    return
```

When parsing fails, the server sends a `400 Bad Request` response instead of continuing with an invalid request.

**Important:** Catching parsing errors doesn't mean the request is fully validated. The server still needs to check whether the HTTP method, path, and protocol version are supported.

### 10. Handling HTTP methods

An HTTP method tells the server what action the client wants to perform on a resource.

The request line contains the method:

```text
GET /hello HTTP/1.1
POST /hello HTTP/1.1
```

Common HTTP methods include:

- `GET`: Retrieve a resource from the server.
- `POST`: Submit data to the server, often to create or process something.
- `PUT`: Create or replace a resource.
- `DELETE`: Delete a resource.

This server currently supports only `GET`. Other methods are rejected with `405 Method Not Allowed`.

The server checks the route before checking the method:

```python
body = routes.get(path)

if body is None:
    # 404 Not Found
elif method != "GET":
    # 405 Method Not Allowed
else:
    # 200 OK
```

This order matters:

- If the path doesn't exist, the server returns `404 Not Found`, regardless of the method.
- If the path exists but the method isn't supported, the server returns `405 Method Not Allowed`.
- If the path exists and the method is `GET`, the server returns `200 OK`.

The `!=` operator means **not equal**. The condition `method != "GET"` checks whether the request method is anything other than `GET`.

The `elif` keyword means **else if**. Python checks its condition only if the preceding `if` condition was false.

A `405 Method Not Allowed` response should include an `Allow` header:

```text
HTTP/1.1 405 Method Not Allowed
Allow: GET
```

This tells the client that the resource supports the `GET` method.

HTTP methods are case-sensitive, so `GET` and `get` are not treated as the same method.

### 11. Validating the HTTP version

The HTTP version is the third part of the request line. The server checks its format before deciding whether it supports that version.

The expected format is:

```text
HTTP/1.1
```

The server separates the protocol name from the version number, then separates the major and minor version numbers:

```python
version_protocol, version_number = version.split("/")
version_major_number, version_minor_number = version_number.split(".")
```

The server checks that:

- The protocol name is `HTTP`.
- The major version contains one ASCII digit.
- The minor version contains one ASCII digit.

The `all()` function checks whether every item in an iterable satisfies a condition. Here, it checks both version-number parts:

```python
all(
    len(x) == 1 and x in "0123456789"
    for x in (version_major_number, version_minor_number)
)
```

The `for` expression checks each version-number part in turn. The condition `x in "0123456789"` makes sure the character is an ASCII digit.

The server currently supports only `HTTP/1.1`. It distinguishes between an invalid version format and a valid but unsupported version:

- Invalid format or a protocol other than `HTTP`: `400 Bad Request`.
- A valid version other than `HTTP/1.1`, such as `HTTP/1.0` or `HTTP/2.0`: `505 HTTP Version Not Supported`.
- `HTTP/1.1`: Continue processing the request.

This distinction matters because a malformed version and a version the server does not support are different situations.

### 12. Receiving complete HTTP headers

A single `recv(1024)` call does not guarantee that the complete HTTP request arrives at once. TCP provides a byte stream, so data sent by the client can arrive in multiple chunks.

For example, the client might send:

```text
GET /hello HTTP/1.1\r\nHost: localhost\r\n\r\n
```

The server might receive that data across more than one `recv()` call. It must accumulate the bytes before trying to parse the request.

The server uses a loop:

```python
request_data = b''

while True:
    received_data = client_connection.recv(1024)

    if not received_data:
        if request_data:
            response = build_response(status_code=400)
            client_connection.sendall(response)
        return

    request_data += received_data

    if b"\r\n\r\n" in request_data:
        break
```

Python and networking concepts:

- `while True`: Repeats the receiving operation until the loop reaches a `break` or `return`.
- `request_data += received_data`: Appends each received chunk to the accumulated bytes.
- `b"\r\n\r\n"`: Marks the end of the HTTP headers. It represents the blank line after the last header.
- `break`: Exits the loop when the complete headers have arrived.
- `if not received_data`: Detects that the client has disconnected.

The receiving loop has two possible outcomes:

- If the complete header terminator arrives, the loop stops and the server processes the request.
- If the client disconnects first, the server closes the connection without a response when no data was received. If it received an incomplete request, it sends `400 Bad Request`.

This allows the server to handle headers arriving in multiple TCP reads instead of assuming that one `recv()` call contains everything.

This loop identifies the end of the headers. Section 13 builds on it by reading the request body using `Content-Length`.

### 13. Receiving HTTP request bodies

An HTTP request can contain a body after its headers. The headers and body are separated by a blank line (`\r\n\r\n`).

The `Content-Length` header tells the server how many bytes to expect in the request body.

```text
POST /hello HTTP/1.1\r\n
Host: localhost\r\n
Content-Length: 5\r\n
\r\n
hello
```

The value `5` means the body contains five bytes.

A complete header does not necessarily mean the complete request has arrived. The body might arrive in the same `recv()` call as the headers or in subsequent calls.

The server separates the headers and initial body using:

```python
received_header, separator, initial_body = request_data.partition(b'\r\n\r\n')
```

It then searches the headers for `Content-Length` and converts its value into an integer.

The server uses a receiving loop to accumulate the remaining body bytes:

```python
remaining_length = received_content_length - len(received_body)

received_body += received_data[:remaining_length]
```

The loop continues until the number of received body bytes matches `Content-Length`.

Python and networking concepts:

- `partition()`: Splits bytes into three parts using a separator.
- `strip()`: Removes surrounding spaces and tabs from the header value.
- `isdigit()`: Checks whether the bytes contain only decimal digits.
- `int()`: Converts the Content-Length value into an integer.
- Slicing (`[:length]`): Takes only the required number of bytes.
- Boolean flags: Track whether a Content-Length header has already appeared.

The server rejects invalid or duplicate `Content-Length` headers with `400 Bad Request`.

If the client disconnects before the complete body arrives, the server also responds with `400 Bad Request`.

The server can now receive request bodies, but it does not yet process their contents. It also does not support chunked transfer encoding.

### 14. Limiting HTTP header size

The server accumulates incoming bytes until it receives the end-of-headers marker (`\r\n\r\n`). Without a maximum size, a client could keep sending header data and cause the server to consume more memory.

The server defines a maximum header size:

```python
MAX_HEADER_SIZE = 8192
```

The limit is 8192 bytes. It includes the request line, header fields, and the final `\r\n\r\n` separator.

The server checks the accumulated size while receiving headers:

- If the header delimiter hasn't arrived, all accumulated bytes are treated as incomplete header data.
- If the delimiter has arrived, the server calculates the header size separately from the body. This matters because headers and body bytes can arrive in the same `recv()` call.

If the header size exceeds the limit, the server returns `431 Request Header Fields Too Large`.

The server uses `>` rather than `>=`, so a header exactly `8192` bytes long is accepted.

Python and networking concepts:

- `len()`: Returns the number of bytes in the accumulated data.
- `partition()`: Separates the headers from the body using the header delimiter.
- Constants: `MAX_HEADER_SIZE` stores the maximum allowed header size so it can be reused in the receiving loop.

The server also has a five-second socket timeout when receiving a request. Section 16 explains how it handles a timeout.

### 15. Limiting HTTP request body size

The `Content-Length` header tells the server how many bytes the client declares in its request body.

Without a maximum body size, a client could declare a very large body and cause the server to accumulate excessive amounts of data in memory.

The server defines a maximum request-body size:

```python
MAX_BODY_SIZE = 1048576
```

The limit is 1 MiB (1,048,576 bytes).

After parsing and validating `Content-Length`, the server checks whether the declared body size exceeds this limit. If it does, the server immediately returns `413 Content Too Large` without waiting to receive the body.

The server uses `>` rather than `>=`, so a body exactly 1 MiB in size is accepted.

Python and networking concepts:

- `int()`: Converts the Content-Length value into an integer.
- `>`: Checks whether the declared body size exceeds the maximum.
- Constants: `MAX_BODY_SIZE` stores the maximum allowed request-body size.

The server now limits both header and request-body sizes. However, it still does not process the body contents or support chunked transfer encoding.

### 16. Handling request timeouts

A blocking socket operation waits until it can complete, data arrives, the connection closes, or an error occurs. Without a timeout, the server could wait indefinitely for a client that starts sending a request but then stops.

The server sets a timeout on each accepted client socket:

```python
client_connection.settimeout(5)
```

This configures blocking socket operations on that client connection to wait up to five seconds. During the request-reading loop, if `recv()` does not receive data before the timeout, Python raises `socket.timeout`.

The server catches that exception and sends `408 Request Timeout`:

```python
try:
    received_data = client_connection.recv(1024)
except socket.timeout:
    response = build_response(status_code=408)
    client_connection.sendall(response)
    return
```

Python and networking concepts:

- `settimeout(5)`: Sets a five-second timeout on blocking operations for the client socket.
- `socket.timeout`: The exception raised when a socket operation exceeds its configured timeout.
- `try` and `except`: Allow the server to handle the timeout instead of terminating the program.
- `408 Request Timeout`: The HTTP response used when the server does not receive the expected request data in time.

This is an **inactivity timeout**, not a total request deadline. Each new blocking `recv()` can wait for up to another five seconds. If a client sends data often enough to avoid the timeout, the entire request can take longer than five seconds.

The timeout applies while the server is receiving both the headers and the request body because both are read through the same receiving loop.

The server handles clients sequentially. A client that stops sending data therefore prevents the server from accepting another client until the current request finishes, the client disconnects, or the timeout is reached.

### 17. Validating the HTTP/1.1 Host header (Checkpoint 18)

An HTTP/1.1 request must include a `Host` header. The header identifies the host that the client wants to reach. This is important because multiple hostnames can share the same IP address.

For example:

```text
GET /hello HTTP/1.1\r\n
Host: localhost\r\n
\r\n
```

The server checks the headers for `Host` and makes sure that:

- A `Host` header is present.
- There is only one `Host` header.
- The value is not empty.

The server also treats header names as case-insensitive, so `Host`, `host`, and `HOST` are treated as the same header.

The implementation uses a Boolean flag to remember whether the header has already appeared:

```python
host_found = False

# inside the header-reading loop
if separator and name.strip().lower() == b'host':
    if host_found:
        raise ValueError

    host_found = True
    host_value = value.strip()

    if not host_value:
        raise ValueError

# after checking all headers
if not host_found:
    raise ValueError
```

If the `Host` header is missing, duplicated, or empty, the server raises `ValueError`. The existing exception handler catches it and sends `400 Bad Request`.

The HTTP version is checked before enforcing this requirement. This matters because the mandatory `Host` field requirement applies to HTTP/1.1. A syntactically valid but unsupported version such as HTTP/1.0 should reach the version check and receive `505 HTTP Version Not Supported`, rather than being rejected for not having a Host header.

Python and networking concepts:

- Boolean flags: `host_found` records whether the header has already appeared.
- `lower()`: Makes the header-name comparison case-insensitive.
- `strip()`: Removes surrounding whitespace from the value before checking whether it is empty.
- `raise ValueError`: Stops header processing when the Host requirement is violated and transfers control to the existing exception handler.

This is basic Host-header validation. The server does not yet validate every header name and line against the complete HTTP field syntax. That is the next step.

## Current routes

| Path | Supported method | Response |
|---|---|---|
| `/` | `GET` | Welcome page (`200 OK`) |
| `/hello` | `GET` | Hello page (`200 OK`) |
| `/about` | `GET` | About Us page (`200 OK`) |
| Any other path | — | `404 Not Found` |
| Existing path with any method other than `GET` | — | `405 Method Not Allowed` |

## Run the server

Developed and tested with Python 3.14. There are no external dependencies.

```bash
python webserver1.1.py
```

The server listens on `127.0.0.1:8888`.

## Test the routes

With the server running, use another terminal:

```bash
curl -i http://127.0.0.1:8888/
curl -i http://127.0.0.1:8888/hello
curl -i http://127.0.0.1:8888/about
curl -i http://127.0.0.1:8888/random
```

Test unsupported methods:

```bash
curl -i -X POST http://127.0.0.1:8888/hello
curl -i -X DELETE http://127.0.0.1:8888/hello
curl -i -X POST http://127.0.0.1:8888/random
```

The `-i` option makes `curl` display the HTTP response headers as well as the body.

## Current limitations

This is a learning project, not a production-ready server. The current implementation:

- Accumulates incoming data until it receives the end-of-headers marker (`\r\n\r\n`). The header size is limited to 8192 bytes. The client socket has a five-second inactivity timeout while receiving request data, but there is no total request deadline.
- Performs basic request-line parsing and validates `Content-Length` and the HTTP/1.1 `Host` header, but does not yet validate every header name and line against the complete HTTP field syntax.
- Receives request bodies using `Content-Length` and limits the declared body size to 1 MiB, but does not process their contents or support `Transfer-Encoding: chunked`.
- Supports only `HTTP/1.1`. Malformed version formats receive `400 Bad Request`, while valid but unsupported versions receive `505 HTTP Version Not Supported`.
- Supports only the `GET` method. Other methods on existing routes receive `405 Method Not Allowed`.
- Handles connections sequentially, one client at a time.
- Closes the connection after each response and does not support persistent connections.
- Runs the server setup directly at the top level instead of inside a `main()` function.
- Does not yet have an automated test suite.
- Does not fully validate conflicting message-framing headers.

## Next things to learn

- Validate HTTP request header names and syntax more thoroughly.
- Process HTTP request-body contents and support the POST method.
- Organize startup code in a `main()` function.
- Add automated tests.
- Learn how WSGI connects a web server to Python web applications.
- Explore handling multiple clients concurrently.

The goal is to understand the pieces of a web server by implementing them step by step.
