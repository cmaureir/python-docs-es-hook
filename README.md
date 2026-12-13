# ganchillo

A small Flask app that receives GitHub pull-request webhooks and posts a
message to a Telegram chat. It announces newly opened PRs and merged PRs
(with a share-on-Twitter link) for the
[python-docs-es](https://github.com/python/python-docs-es) translation.

## Setup

1. Install the dependencies:

   ```sh
   pip install -r requirements.txt
   ```

2. Copy `config.ini.example` to `config.ini` and fill it in:

   | Key       | Meaning                                         |
   |-----------|-------------------------------------------------|
   | `arigato` | Telegram bot token (from @BotFather)            |
   | `shhh`    | Secret configured in the GitHub webhook         |
   | `donde`   | Telegram chat or channel id the bot posts to    |

   `config.ini` is git-ignored; never commit it.

3. In the GitHub repository, add a webhook:
   - Payload URL: `https://<your-host>/webhook`
   - Content type: `application/json`
   - Secret: the value of `shhh`
   - Events: *Pull requests*

## Running

```sh
./run.sh
```

This serves the app with gunicorn on port 5000. Put a reverse proxy (nginx,
Caddy) in front of it for TLS, and consider binding to `127.0.0.1` instead
of `0.0.0.0`.

Requests are accepted only with a valid `X-Hub-Signature-256` header.

## License

MIT, see [LICENSE](LICENSE).
