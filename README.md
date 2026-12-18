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
| `parse_request(request_data)` | Decode the request and return the method, path, and version. |
| `build_response(path, method)` | Check the route and method, build the HTTP status line and headers, and return response bytes. |
| `handle_client(client_connection)` | Receive a request, call the other functions, and send the response. |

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
if not request_data:
    print("No data received from client.")
    return
```

- `if not request_data` checks whether the received data is empty.
- `return` exits the current function immediately.
- This prevents the server from trying to parse an empty request.

This is an example of an **early return**, where a function exits before executing its remaining instructions.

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

## Current routes

| Path | Supported method | Response |
|---|---|---|
| `/` | `GET` | Welcome page (`200 OK`) |
| `/hello` | `GET` | Hello page (`200 OK`) |
| `/about` | `GET` | About Us page (`200 OK`) |
| Any other path | — | `404 Not Found` |
| Existing path with any method other than `GET` | — | `405 Method Not Allowed` |

## Run the server

Requirements: Python 3.14 or later. There are no external dependencies.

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

- Reads each request with one `recv(1024)` call. TCP is a byte stream, so a request may arrive in more than one read.
- Performs basic request-line parsing, but does not fully validate HTTP request syntax.
- Does not validate the HTTP protocol version.
- Supports only the `GET` method. Other methods receive `405 Method Not Allowed`.
- Handles connections sequentially, one client at a time.
- Closes the connection after each response and does not support persistent connections.

## Next things to learn

- Validate the HTTP request line and protocol version more thoroughly.
- Understand how to receive a complete request when it arrives in multiple TCP reads.
- Organize startup code in a `main()` function.
- Add automated tests.
- Learn how WSGI connects a web server to Python web applications.
- Explore handling multiple clients concurrently.

The goal is to understand the pieces of a web server by implementing them step by step.
