"""Blogger diagnostics with no post creation or deletion."""
import json
import os

from blogger_diagnostic import diagnose
from main import BLOG, request, save


def run():
    credentials = {key: os.environ['GOOGLE_' + key.upper()]
                   for key in ('client_id', 'client_secret', 'refresh_token')}
    token = request('POST', 'https://oauth2.googleapis.com/token',
                    data={**credentials, 'grant_type':'refresh_token'}).json()['access_token']
    report = diagnose(token, BLOG, save, probe=False, client_id=credentials['client_id'])
    print('::notice::' + json.dumps(report))


if __name__ == '__main__':
    run()
