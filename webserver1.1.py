import socket

HOST = "127.0.0.1"
PORT = 8888

# create a tcp socket
listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# allow reusing the address
listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

# bind the socket to host and port
listen_socket.bind((HOST, PORT))

# start listening for connections
listen_socket.listen(1)

print(f"Listening on {HOST}:{PORT}")

while True:

    # accept a client connection
    client_connection, client_address = listen_socket.accept()

    with client_connection:

        # receive up to 1024 bytes
        request_data = client_connection.recv(1024)

        # decode request to string
        request_text = request_data.decode('utf-8')

        # extract method, path, and version
        request_lines = request_text.splitlines()
        method, path, version = request_lines[0].split()
        print(f'Method: {method}')
        print(f'Path: {path}')
        print(f'Version: {version}')

        match path:
            case '/':
                body = b'<h1>Welcome</h1>'
                status_line = "HTTP/1.1 200 OK"

            case '/hello':
                body = b'<h1>Hello</h1>'
                status_line = "HTTP/1.1 200 OK"

            case '/about':
                body = b'<h1>About Us</h1>'
                status_line = "HTTP/1.1 200 OK"

            case _:
                body = b'<h1>404 Not Found</h1>'
                status_line = "HTTP/1.1 404 Not Found"

        headers = (
            f"{status_line}\r\n"
            "Content-Type: text/html; charset=utf-8\r\n"
            f"Content-Length: {len(body)}\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode("utf-8")

        response = headers + body

        client_connection.sendall(response)



