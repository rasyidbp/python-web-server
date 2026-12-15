# Python Web Server

A small HTTP server built from scratch in Python using the built-in `socket` module. This is a hands-on learning project based on Ruslan Spivak's [Let's Build A Web Server](https://ruslanspivak.com/lsbaws-part1/) tutorial.

## Current Features

- Creates a TCP socket and listens on `127.0.0.1:8888`.
- Receives and parses basic HTTP requests.
- Extracts the HTTP method, path, and version.
- Routes requests to `/`, `/hello`, and `/about`.
- Returns a `404 Not Found` response for unknown paths.
- Sends basic HTML responses with HTTP headers.

## Requirements

- Python 3.14 or later
- No external dependencies

## Run

```bash
python webserver1.1.py
```

Then open http://127.0.0.1:8888/ in your browser.

## Available Routes

| Path | Response |
|---|---|
| `/` | Welcome page |
| `/hello` | Hello page |
| `/about` | About page |
| Any other path | 404 Not Found |

This project is for learning purposes and is not intended for production use.
