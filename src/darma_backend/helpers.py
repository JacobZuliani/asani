import sys
import json
import traceback

import slack_sdk
from fastapi import Request
from fastapi.encoders import jsonable_encoder
from google.cloud.secretmanager import SecretManagerServiceClient

from asani_backend import PROJECT_ID, GCL_CLIENT


def get_secret(secret_name: str):
    client = SecretManagerServiceClient()
    secret_path = client.secret_version_path(PROJECT_ID, secret_name, "latest")
    response = client.access_secret_version(request={"name": secret_path})
    return response.payload.data.decode("UTF-8")


def send_slack_message(request: Request, message: str):
    try:
        client = slack_sdk.WebClient(token=get_secret("slackbot-token"))
        client.chat_postMessage(channel="asani-user-activity", text=message)
    except Exception as e:
        exc_type, exc_value, exc_traceback = sys.exc_info()
        traceback_details = traceback.format_exception(exc_type, exc_value, exc_traceback)
        traceback_str = "".join(traceback_details)

        message = f"Failed to send slack message!\nERROR:\n{str(e)}"
        log(request, message=message, severity="ERROR", traceback=traceback_str)


def _make_serializeable(obj):
    """
    Recursively traverses a nested dict swapping any:
      - tuple -> list
      - bytes -> str
    """
    if isinstance(obj, tuple) or isinstance(obj, list):
        return [_make_serializeable(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: _make_serializeable(value) for key, value in obj.items()}
    elif isinstance(obj, bytes):
        return str(obj)
    else:
        print(type(obj))
        return obj


def _loggable_request(request: Request):
    keys = ["asgi", "client", "headers", "http_version", "method", "path", "path_params"]
    keys.extend(["query_string", "raw_path", "root_path", "scheme", "server", "state", "type"])
    scope = {key: request.scope.get(key) for key in keys}
    request_dict = {
        "scope": scope,
        "url": str(request.url),
        "base_url": str(request.base_url),
        "headers": request.headers,
        "query_params": request.query_params,
        "path_params": request.path_params,
        "cookies": request.cookies,
        "client": request.client,
        "method": request.method,
    }
    # google cloud logging won't log tuples or bytes objects.
    request_dict = _make_serializeable(request_dict)

    from pprint import pprint

    pprint(request_dict)

    return request_dict


def log(request: Request, message: str, severity="DEBUG", **kw):
    struct = dict(message=message, request=_loggable_request(request), **kw)
    GCL_CLIENT.log_struct(struct, severity=severity)
    print(f"{severity}: {struct}")
