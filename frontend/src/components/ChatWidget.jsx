import { useEffect, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { api } from '../api/client';

const generalSuggestedQuestions = [
  'What does the strain score measure?',
  'Which countries had the strongest recovery?',
  'Which indicators appear associated with weaker performance?',
];

export function ChatWidget() {
  const location = useLocation();
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [failedRequest, setFailedRequest] = useState(null);
  const [configStatus, setConfigStatus] = useState('unchecked');
  const messagesEndRef = useRef(null);
  const viewContext = getViewContext(location);
  const suggestedQuestions = getSuggestedQuestions(viewContext);

  useEffect(() => {
    if (!isOpen) return undefined;

    let active = true;
    api.meta()
      .then(metadata => {
        if (active) setConfigStatus(metadata.ai_enabled ? 'enabled' : 'disabled');
      })
      .catch(() => {
        if (active) setConfigStatus('unavailable');
      });

    return () => {
      active = false;
    };
  }, [isOpen]);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isLoading, isOpen, error]);

  async function requestAnswer(question, history, addQuestion, requestContext) {
    setError('');
    setFailedRequest(null);
    setIsLoading(true);
    if (addQuestion) {
      setMessages(current => [...current, {
        role: 'user',
        content: question,
        viewContext: requestContext,
      }]);
    }

    try {
      const response = await api.chat(question, history, requestContext);
      setMessages(current => [...current, {
        role: 'assistant',
        content: response.answer,
        viewContext: requestContext,
      }]);
    } catch (requestError) {
      setError(requestError.message || 'The assistant could not respond. Please try again.');
      setFailedRequest({ question, history, viewContext: requestContext });
    } finally {
      setIsLoading(false);
    }
  }

  function submitQuestion(event) {
    event?.preventDefault();
    const question = draft.trim();
    if (!question || isLoading || configStatus === 'disabled') return;

    const history = messages.slice(-8).map(({ role, content }) => ({ role, content }));
    setDraft('');
    void requestAnswer(question, history, true, viewContext);
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submitQuestion();
    }
  }

  return (
    <div className="fixed bottom-4 right-4 z-50 sm:bottom-6 sm:right-6">
      {isOpen ? (
        <section
          aria-labelledby="sanivox-chat-title"
          aria-modal="false"
          className="flex w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-3xl border border-gray-200 bg-white shadow-2xl shadow-gray-900/20 sm:w-[380px]"
          role="dialog"
          style={{ height: 'min(620px, calc(100dvh - 2rem))' }}
        >
          <header className="chat-widget-header flex shrink-0 items-center justify-between gap-3 px-4 py-3.5">
            <div className="flex min-w-0 items-center gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-white/15">
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M8 10h8m-8 4h5m-8 6 1.7-3.4A8 8 0 1 1 20 12a8 8 0 0 1-8 8H5z" />
                </svg>
              </span>
              <div className="min-w-0">
                <h2 id="sanivox-chat-title" className="truncate text-sm font-bold">Sanivox data assistant</h2>
                <p className="chat-widget-subtitle mt-0.5 text-xs">Questions about indicators, methods, and synthetic data</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              aria-label="Close chat"
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-white/80 transition hover:bg-white/15 hover:text-white"
            >
              <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="m6 6 12 12M18 6 6 18" />
              </svg>
            </button>
          </header>

          <div
            aria-label="Chat messages"
            aria-live="polite"
            className="flex-1 space-y-3 overflow-y-auto bg-gray-50 p-4"
            role="log"
          >
            <div className="max-w-[90%] rounded-2xl rounded-tl-md border border-gray-200 bg-white px-3.5 py-3 text-sm leading-relaxed text-gray-700 shadow-sm">
              Ask about this dashboard, its methods, or the synthetic data. Choose an example below or ask your own question. I can explain available measures and patterns, but I do not provide diagnoses, personal medical advice, operational recommendations, or validated forecasts.
            </div>
            {messages.map((message, index) => (
              <div
                key={`${message.role}-${index}`}
                className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div className={`max-w-[90%] whitespace-pre-wrap rounded-2xl px-3.5 py-3 text-sm leading-relaxed ${
                  message.role === 'user'
                    ? 'rounded-tr-md bg-blue-100 text-blue-900'
                    : 'rounded-tl-md border border-gray-200 bg-white text-gray-700 shadow-sm'
                }`}>
                  {message.viewContext && (
                    <span className="mb-1 block text-[10px] font-medium uppercase tracking-wide opacity-70">
                      Context: {message.viewContext.countries.join(', ')}
                    </span>
                  )}
                  {message.role === 'assistant'
                    ? renderAssistantContent(message.content)
                    : message.content}
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="rounded-2xl rounded-tl-md border border-gray-200 bg-white px-3.5 py-3 text-sm text-gray-500 shadow-sm">
                  Looking through the data…
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {viewContext && (
            <p className="shrink-0 border-t border-gray-100 bg-white px-4 py-2 text-xs text-gray-600" aria-live="polite">
              {viewContext.view === 'country' ? 'Current country' : 'Selected comparison'}:
              {' '}{viewContext.countries.join(', ')}
            </p>
          )}

          {configStatus === 'checking' && (
            <p className="shrink-0 border-t border-gray-100 bg-white px-4 py-2 text-xs text-gray-500" role="status">
              Checking AI assistant configuration…
            </p>
          )}
          {configStatus === 'disabled' && (
            <p className="shrink-0 border-t border-amber-200 bg-amber-50 px-4 py-2.5 text-xs leading-relaxed text-amber-900" role="status">
              The AI assistant is not configured on this server. Set LLM_PROVIDER, LLM_MODEL, and LLM_API_KEY in the backend environment; OpenAI-compatible providers also need LLM_BASE_URL. Never put API keys in frontend code.
            </p>
          )}
          {configStatus === 'unavailable' && (
            <p className="shrink-0 border-t border-amber-200 bg-amber-50 px-4 py-2.5 text-xs leading-relaxed text-amber-900" role="status">
              Could not check the assistant configuration. You can still try a question; the backend may be unreachable.
            </p>
          )}

          <div
            aria-label="Suggested Sanivox questions"
            className="flex shrink-0 gap-2 overflow-x-auto border-t border-gray-100 bg-white px-3.5 py-2.5"
            role="group"
          >
            {suggestedQuestions.map(question => (
              <button
                key={question}
                type="button"
                onClick={() => {
                  if (isLoading || configStatus === 'disabled') return;
                  const history = messages.slice(-8).map(({ role, content }) => ({ role, content }));
                  setDraft('');
                  void requestAnswer(question, history, true, viewContext);
                }}
                disabled={isLoading || configStatus === 'disabled'}
                className="shrink-0 whitespace-nowrap rounded-full border border-gray-200 bg-gray-50 px-3 py-1.5 text-left text-xs font-medium text-gray-600 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {question}
              </button>
            ))}
          </div>

          {error && (
            <div className="flex shrink-0 items-center justify-between gap-3 border-t border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-800" role="alert">
              <span>{error}</span>
              {failedRequest && (
                <button
                  type="button"
                  onClick={() => void requestAnswer(
                    failedRequest.question,
                    failedRequest.history,
                    false,
                    failedRequest.viewContext
                  )}
                  className="shrink-0 font-semibold underline underline-offset-2"
                >
                  Retry
                </button>
              )}
            </div>
          )}

          <form onSubmit={submitQuestion} className="shrink-0 border-t border-gray-200 bg-white p-3">
            <div className="flex items-end gap-2">
              <label className="sr-only" htmlFor="sanivox-chat-input">Ask a question about the data</label>
              <textarea
                id="sanivox-chat-input"
                rows={2}
                maxLength={1200}
                value={draft}
                onChange={event => setDraft(event.target.value)}
                onKeyDown={handleKeyDown}
                disabled={configStatus === 'disabled'}
                placeholder={configStatus === 'disabled' ? 'Assistant not configured' : 'Ask about countries, trends, or metrics…'}
                className="max-h-28 min-h-11 flex-1 resize-none rounded-2xl border border-gray-200 bg-gray-50 px-3.5 py-2.5 text-sm text-gray-800 outline-none transition placeholder:text-gray-400 focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
              />
              <button
                type="submit"
                disabled={!draft.trim() || isLoading || configStatus === 'disabled'}
                aria-label="Send question"
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-45"
              >
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="m5 12 14-7-4 14-3-6-7-1zm7 1 7-8" />
                </svg>
              </button>
            </div>
            <p className="mt-2 text-center text-[10px] leading-relaxed text-gray-500">
              Synthetic data only. No clinical advice or operational recommendations. Do not enter personal or patient information. Uploaded CSV files are not shared with this assistant.
            </p>
          </form>
        </section>
      ) : (
        <button
          type="button"
          onClick={() => {
            setConfigStatus('checking');
            setIsOpen(true);
          }}
          aria-label="Open Sanivox data assistant"
          className="chat-widget-launcher flex h-14 items-center gap-2.5 rounded-full px-4 text-sm font-semibold text-white shadow-lg shadow-teal-950/25 transition hover:-translate-y-0.5 focus:outline-none focus:ring-4 focus:ring-blue-200"
        >
          <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M8 10h8m-8 4h5m-8 6 1.7-3.4A8 8 0 1 1 20 12a8 8 0 0 1-8 8H5z" />
          </svg>
          Ask Sanivox
        </button>
      )}
    </div>
  );
}

function getSuggestedQuestions(viewContext) {
  if (viewContext?.view === 'comparison') {
    return [
      'Summarize the differences between these countries.',
      'Which indicator values stand out in this comparison?',
      'What data points should I investigate further?',
    ];
  }
  if (viewContext?.view === 'country') {
    return [
      "Summarize this country's strain and recovery.",
      'What do the available phase values show?',
      'What data points should I investigate further?',
    ];
  }
  return generalSuggestedQuestions;
}

function renderAssistantContent(content) {
  const blocks = content.split(/\n\s*\n/).filter(block => block.trim());

  return (
    <div className="space-y-2">
      {blocks.map((block, blockIndex) => {
        const lines = block.split('\n');
        const bulletItems = lines.map(line => line.match(/^\s*[-*]\s+(.+)$/));
        if (bulletItems.every(Boolean)) {
          return (
            <ul key={blockIndex} className="list-disc space-y-1 pl-5">
              {bulletItems.map((match, itemIndex) => (
                <li key={itemIndex}>{renderInlineText(match[1], `${blockIndex}-${itemIndex}`)}</li>
              ))}
            </ul>
          );
        }

        const numberedItems = lines.map(line => line.match(/^\s*\d+[.)]\s+(.+)$/));
        if (numberedItems.every(Boolean)) {
          return (
            <ol key={blockIndex} className="list-decimal space-y-1 pl-5">
              {numberedItems.map((match, itemIndex) => (
                <li key={itemIndex}>{renderInlineText(match[1], `${blockIndex}-${itemIndex}`)}</li>
              ))}
            </ol>
          );
        }

        const heading = lines[0].match(/^#{1,3}\s+(.+)$/);
        const paragraphLines = heading ? lines.slice(1) : lines;
        return (
          <div key={blockIndex}>
            {heading && <h3 className="mb-1 font-semibold text-gray-800">{renderInlineText(heading[1], `${blockIndex}-heading`)}</h3>}
            {paragraphLines.length > 0 && (
              <p>
                {paragraphLines.map((line, lineIndex) => (
                  <span key={lineIndex}>
                    {lineIndex > 0 && <br />}
                    {renderInlineText(line, `${blockIndex}-${lineIndex}`)}
                  </span>
                ))}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}

function renderInlineText(text, keyPrefix) {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={`${keyPrefix}-${index}`}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}

function getViewContext(location) {
  const countryMatch = location.pathname.match(/^\/country\/([A-Za-z]{3})\/?$/);
  if (countryMatch) {
    return { view: 'country', countries: [countryMatch[1].toUpperCase()] };
  }

  if (location.pathname !== '/comparison') return null;
  const countries = [...new Set(
    (new URLSearchParams(location.search).get('countries') || '')
      .split(',')
      .map(iso3 => iso3.trim().toUpperCase())
      .filter(Boolean)
  )];
  if (!countries.length || countries.length > 5) return null;
  return { view: 'comparison', countries };
}
