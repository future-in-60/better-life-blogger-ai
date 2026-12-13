"""Local integrity checks for the independent research audit. No request bodies in logs."""
import hashlib
import json

from resilience import ServicePaused


def digest(value):
    data = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(data.encode()).hexdigest()


def pending_digest(state):
    return digest([state[k] for k in ('question', 'keys', 'seen', 'pending')])


def payload(prompt):
    return json.loads(prompt[prompt.index('{"question":'):])


def describe(prompt, schema, model, limit):
    data = payload(prompt)
    docs = data['documents']
    contexts = data.get('original_paragraphs', {})
    return dict(model=model, max_output_tokens=limit, prompt_bytes=len(prompt.encode()),
                prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                schema_sha256=digest(schema), documents_sha256=digest(docs),
                items=sum(map(len, docs.values())), contexts=len(contexts),
                context_bytes=sum(len(t.encode()) for t in contexts.values()),
                prior=len(data.get('prior', [])))


def validate(prompt, result):
    from research893 import REASONS
    if not isinstance(result, dict) or not all(isinstance(result.get(k), list)
                                               for k in ('excerpts', 'rejections')):
        raise ServicePaused('Missing structured audit arrays')
    available = {k for doc in payload(prompt)['documents'].values() for k in doc}
    ids = result['excerpts'].copy()
    for row in result['rejections']:
        if not isinstance(row, dict) or row.get('reason') not in REASONS:
            raise ServicePaused('Invalid audit rejection')
        ids.append(row.get('id'))
    for key in ids:
        if not isinstance(key, str) or key not in available:
            raise ServicePaused('Unknown, duplicate or contradictory audit ID')
        available.remove(key)
    # Unreported IDs are never counted as evidence.
    return result


def validate_raw(prompt, result):
    if any('MAX_TOKENS' in str(c.finish_reason) for c in getattr(result, 'candidates', None) or []):
        raise ServicePaused('Truncated research audit')
    try:
        value = json.loads(result.text)
    except (TypeError, ValueError):
        raise ServicePaused('Malformed research audit') from None
    validate(prompt, value)


def outcome(response=None, error=None):
    """Never serialize SDK objects, error text, or raw response headers."""
    info = {}
    if error is not None:
        code = getattr(error, 'code', None)
        if type(code) is int and 100 <= code <= 599:
            info['http'] = code
        name = type(error).__name__
        info['sdk_error'] = name if name in (
            'ServerError', 'ClientError', 'APIError', 'TimeoutError', 'ReadTimeout',
            'ConnectTimeout', 'ConnectError', 'ConnectionError', 'RemoteProtocolError'
        ) else 'OtherError'
        response = getattr(error, 'response', None)
    else:
        response = getattr(response, 'sdk_http_response', None)
    headers = getattr(response, 'headers', None) or {}
    for key in ('x-request-id', 'x-goog-request-id', 'x-guploader-uploadid'):
        value = headers.get(key)
        if isinstance(value, str) and value:
            info['request_id_sha256'] = hashlib.sha256(value.encode()).hexdigest()
            break
    return info
