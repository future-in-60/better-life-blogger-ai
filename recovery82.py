"""One minimal live request without transport or application retries."""
import os
import budget82 as budget
from google.genai import types

if __name__ == '__main__':
    before=budget.read()
    if not budget.LEDGER.exists() or sum(before['stages'].values())!=76:
        raise SystemExit('Expected prior usage checkpoint is missing or changed')
    model=os.environ['GEMINI_MODEL']
    client=budget.client()
    result=budget.invoke('recovery', client.models.generate_content,
                         estimate=1024, model=model, contents='Reply only with the word OK.',
                         config=types.GenerateContentConfig(max_output_tokens=256,temperature=0))
    if (result.text or '').strip().strip('.').upper()!='OK':
        raise SystemExit('Unexpected recovery response')
    print('::notice::Gemini recovery OK. One request. Model '+model)
