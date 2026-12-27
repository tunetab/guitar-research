# Tutor providers

The prepared provider runs locally. `OpenAICompatibleProvider` accepts a caller
supplied client exposing `client.chat.completions.create`. Importing or constructing
the adapter makes no requests. The project does not install an API SDK or select a
model, endpoint, or credentials automatically.

## Setup

For an authorized provider experiment, configure a compatible client with its
credentials, endpoint, request timeout and retry policy. Supply the model name and
the contents of `prompts/guitar-tutor.md` to the adapter. Use
`run_tutor(context, provider, run_id, output_dir, mode="provider")` to run it.
The default mode rejects this adapter before making a request. Select a budget and
confirm provider pricing before enabling a paid experiment.

The prompt combines musical research and teaching in one instruction. It
separates evidence gathering, curriculum selection and Explore explanations.
The current Lesson schema represents these explanations as blocks. It does
not expose a dedicated composition-map or audio-rendering request contract.
The tutor should report unavailable evidence and assets without inventing
links or recording timestamps. The available tools provide summaries and
bounded score views, with no external research or direct audio listening.

The adapter uses Chat Completions function calls, JSON object output and
`max_completion_tokens`. The Lesson schema is supplied in the system message.
The runner validates the returned lesson, evidence and fragment bounds. Providers
must support these request fields. Client configuration can disable automatic
retries when each request needs to be accounted for individually.

## Limits and metrics

The runner allows at most 12 tool calls. Each tool response has its own byte
limit, with a 24 KB cumulative limit. The adapter limits serialized requests to
65,536 bytes by default and output to 4,096 tokens per request. A run can make up
to 13 provider requests. The byte limit is not a token count.

The adapter rejects malformed responses, refusals, incomplete responses and
unknown tools. Failed runs retain observable events and receive no substitute lesson.
Token totals are null when any completed provider response lacks the corresponding
usage field. Cost remains null unless both totals and caller supplied `TokenRates`
are available. Rates are USD per million input and output tokens. The estimate uses
those rates for all tokens and does not account for discounts or other fees.

The adapter has been exercised with an in-memory fake client. No live provider
request is made by the test suite.
