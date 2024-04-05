import os
import sys
import json
import traceback
from typing import Optional, Union

import slack_sdk
from fastapi import Request
from google.cloud import logging
from google.cloud.firestore import DocumentSnapshot
from google.cloud.secretmanager import SecretManagerServiceClient

from darma_backend import PROJECT_ID


def get_secret(secret_name: str):
    client = SecretManagerServiceClient()
    secret_path = client.secret_version_path(PROJECT_ID, secret_name, "latest")
    response = client.access_secret_version(request={"name": secret_path})
    return response.payload.data.decode("UTF-8")


class Logger:
    def __init__(
        self,
        request: Request,
        gcl_client: logging.Client,
        can_tell_slack: bool,
        user_doc: Optional[Union[DocumentSnapshot, dict]] = {},  # <- understand implications !
    ):
        self.request = request
        self.user = {"name": user_doc.get("name"), "email": user_doc.get("email")}
        self.user_prefix = f"{self.user['name']} ({self.user['email']}) " if user_doc else ""
        self.gcl_client = gcl_client
        self.can_tell_slack = can_tell_slack
        if self.can_tell_slack:
            self.slack_token = get_secret("slackbot-token")
        self.in_dev = os.environ.get("IN_DEV") == "True"

    def _loggable_request(self):
        return json.dumps(vars(self.request), skipkeys=True, default=lambda o: "<not serializable>")

    def _send_slack_message(self, message: str):
        try:
            client = slack_sdk.WebClient(token=self.slack_token)
            client.chat_postMessage(channel="user-activity", text=message)
        except Exception as e:
            self.can_tell_slack = False
            self.log_exception(e)
            self.can_tell_slack = True

    def log(
        self,
        msg: str,
        tell_slack: bool = False,
        **kw,
    ):
        request = self._loggable_request()
        message = f"{self.user_prefix}{msg}"
        struct = dict(message=message, user=self.user, request=request, **kw)
        self.gcl_client.log_struct(struct)

        if self.in_dev:
            print(message)

        if tell_slack and self.can_tell_slack:
            self._send_slack_message(message, token=self.slack_token, gcl_client=self.gcl_client)

    def log_exception(self, e: Exception, tell_slack: bool = True, **kw):
        exc_type, exc_value, exc_traceback = sys.exc_info()
        traceback_details = traceback.format_exception(exc_type, exc_value, exc_traceback)
        traceback_str = "".join(traceback_details)

        if tell_slack and self.can_tell_slack:
            status_code = getattr(e, "status_code", 500)
            path = self.request.url.path
            job_id = path.split("job_id/")[1].split("/")[0] if "job_id" in path else "???"
            message = f"{self.user_prefix}received error: {status_code} for job `{job_id}`!"
            self._send_slack_message(message, token=self.slack_token, gcl_client=self.gcl_client)

        struct = {
            "severity": "ERROR",
            "message": str(e),
            "traceback": traceback_str,
            "request": self._loggable_request(),
            "user": self.user,
            **kw,
        }
        self.gcl_client.log_struct(struct)
