import socket

HOST = "127.0.0.1"
PORT = 8888
MAX_HEADER_SIZE = 8192
MAX_BODY_SIZE = 1048576
VALID_HEADER_CHARS = b"!#$%&'*+-.^_`|~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

# create a tcp socket
listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# allow reusing the address
listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

# bind the socket to host and port
listen_socket.bind((HOST, PORT))

# start listening for connections
listen_socket.listen(1)

print(f"Listening on {HOST}:{PORT}")

# path dictionary
routes = {
    "/": b"<h1>Welcome</h1>",
    "/hello": b"<h1>Hello</h1>",
    "/about": b"<h1>About Us</h1>"
}


def parse_request(request_data):
    try:
        # decode request to string
        request_text = request_data.decode('utf-8')

        # separate the request into lines
        request_lines = request_text.splitlines()

        # extract method, path, and version
        method, path, version = request_lines[0].split()

        return method, path, version
    # split error, index error, decode error handler
    except (ValueError, IndexError, UnicodeDecodeError):
        print('Error malformed request.')
        return None

def build_response(path=None, method=None, status_code=200):
    allow_header = ""

    if status_code == 400:
        body = b"<h1>400 Bad Request</h1>"
        status_line = "HTTP/1.1 400 Bad Request"

    elif status_code == 505:
        body = b"<h1>505 HTTP Version Not Supported</h1>"
        status_line = "HTTP/1.1 505 HTTP Version Not Supported"

    elif status_code == 431:
        body = b'<h1>431 Request Header Fields Too Large</h1>'
        status_line = 'HTTP/1.1 431 Request Header Fields Too Large'

    elif status_code == 413:
        body = b'<h1>413 Content Too Large</h1>'
        status_line = 'HTTP/1.1 413 Content Too Large'

    elif status_code == 408:
        body = b'<h1>408 Request Timeout</h1>'
        status_line = 'HTTP/1.1 408 Request Timeout'

    else:
        # look up the requested path
        body = routes.get(path)

        # check whether the route exists
        if body is None:
            body = b"<h1>404 Not Found</h1>"
            status_line = "HTTP/1.1 404 Not Found"

        else:

            if method != 'GET':
                body = b"<h1>405 Method Not Allowed</h1>"
                status_line = "HTTP/1.1 405 Method Not Allowed"
                allow_header = "Allow: GET\r\n"

            else:
                status_line = "HTTP/1.1 200 OK"

    # build headers
    headers = (
        f"{status_line}\r\n"
        f"{allow_header}"
        "Content-Type: text/html; charset=utf-8\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode("utf-8")

    response = headers + body

    return response

def handle_client(client_connection):
    request_data = b''
    received_header = b''
    received_body = b''
    received_content_length = 0
    header_received = False
    content_length_found = False
    header_size = 0
    client_connection.settimeout(5)
    host_found = False

    while True:
        # timeout handler
        try:
            # receive request
            received_data = client_connection.recv(1024)
        except socket.timeout:
            response = build_response(status_code=408)
            client_connection.sendall(response)
            return

        # check if client disconnected
        if not received_data:

            # check if header or body is incomplete
            if (
                (not header_received and request_data)
                or (header_received and len(received_body) < received_content_length)
            ):
                # return malformed request
                response = build_response(status_code=400)
                client_connection.sendall(response)

            return

        # check if header is not finished
        if not header_received:
            request_data += received_data

            # check if header delimiter exists
            if b'\r\n\r\n' not in request_data:
                header_size = len(request_data)
                # if header size surpass the limit
                if header_size > MAX_HEADER_SIZE:
                    response = build_response(status_code=431)
                    client_connection.sendall(response)
                    return

                # reset loop if header not complete and header size havent exceeds the limit
                continue

            # separate header and body
            received_header, separator, initial_body = request_data.partition(b'\r\n\r\n')
            header_received = True
            header_size = len(received_header + separator)
            # check if header size exceeds the limit
            if header_size > MAX_HEADER_SIZE:
                response = build_response(status_code=431)
                client_connection.sendall(response)
                return

            try:
                # version support handler
                method, path, version = received_header.split(b'\r\n', 1)[0].split()
                version_protocol, version_number = version.split(b'/')
                version_major_number, version_minor_number = version_number.split(b'.')
                # check if version is valid format
                if version_protocol == b'HTTP' and all(
                    len(x) == 1 and x in b'0123456789'
                    # loop both version number as x
                    for x in (version_major_number, version_minor_number)):
                    # check if its 1.1
                    if version != b'HTTP/1.1':
                        response = build_response(status_code=505)
                        client_connection.sendall(response)
                        return
                # return malformed request
                else:
                    response = build_response(status_code=400)
                    client_connection.sendall(response)
                    return
                
                # split header to lines start loop at index 1 cause its not a header
                for header in received_header.split(b'\r\n')[1:]:
                    name, separator, value = header.partition(b':')

                    # if header does not have a colon or a name
                    if not separator or not name:
                        raise ValueError

                    # if header name contains invalid characters
                    for char in name:
                        if char not in VALID_HEADER_CHARS:
                            raise ValueError

                    # find the content length header
                    if name.lower() == b'content-length':

                        # chek if there is duplicate content length
                        if content_length_found:
                            raise ValueError

                        # strip content length spaces and tabs
                        content_length = value.strip(b' \t')

                        # check if content length empty or not digits
                        if not content_length or not content_length.isdigit():
                            raise ValueError

                        received_content_length = int(content_length)
                        content_length_found = True

                    # find host header
                    if name.lower() == b'host':

                        # if there is duplicate host
                        if host_found:
                            raise ValueError

                        host_found = True

                        host_value = value.strip()

                        # if host is empty
                        if not host_value:
                            raise ValueError

                # if no host header found
                if not host_found:
                    raise ValueError

            except ValueError:
                response = build_response(status_code=400)
                client_connection.sendall(response)
                return

            # if received content lenght exceeds limit return 413
            if received_content_length > MAX_BODY_SIZE:
                response = build_response(status_code=413)
                client_connection.sendall(response)
                return

            # append initial body until received content length
            received_body = initial_body[:received_content_length]

        else:
            # calculate remaining body length
            remaining_length = received_content_length - len(received_body)

            # append received body
            received_body += received_data[:remaining_length]

        # check if complete body received
        if len(received_body) >= received_content_length:
            break


    # extract method, path, and version
    parsed_request = parse_request(received_header)

    # check if request is malformed
    if parsed_request is None:
        response = build_response(status_code=400)
        client_connection.sendall(response)
        return

    method, path, version = parsed_request
    # version checker
    try:
        version_protocol, version_number = version.split('/')
        version_major_number, version_minor_number = version_number.split('.')
        # check if version is valid format
        if version_protocol == 'HTTP' and all(
            len(x) == 1 and x in '0123456789'
            # loop both version number as x
            for x in (version_major_number, version_minor_number)):
            # check if its 1.1
            if version == 'HTTP/1.1':
                print(f'Method: {method}')
                print(f'Path: {path}')
                print(f'Version: {version}\n')

                response = build_response(path, method)

                # send response
                client_connection.sendall(response)
                return
            # return unsuported version
            else:
                response = build_response(status_code=505)
                client_connection.sendall(response)
                return
        # return malformed request
        else:
            response = build_response(status_code=400)
            client_connection.sendall(response)
            return

    # split error handler, return malformed request
    except ValueError:
        response = build_response(status_code=400)
        client_connection.sendall(response)
        return

while True:
    # accept a client connection
    client_connection, client_address = listen_socket.accept()

    with client_connection:
        handle_client(client_connection)
