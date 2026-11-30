import { useEffect, useRef, useState } from 'react';
import { api } from '../api/client';

const suggestedQuestions = [
  'What does the strain score measure?',
  'Which countries had the strongest recovery?',
  'What are the main workforce correlations?',
];

export function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [failedRequest, setFailedRequest] = useState(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isLoading, isOpen, error]);

  async function requestAnswer(question, history, addQuestion) {
    setError('');
    setFailedRequest(null);
    setIsLoading(true);
    if (addQuestion) {
      setMessages(current => [...current, { role: 'user', content: question }]);
    }

    try {
      const response = await api.chat(question, history);
      setMessages(current => [...current, { role: 'assistant', content: response.answer }]);
    } catch (requestError) {
      setError(requestError.message || 'The assistant could not respond. Please try again.');
      setFailedRequest({ question, history });
    } finally {
      setIsLoading(false);
    }
  }

  function submitQuestion(event) {
    event?.preventDefault();
    const question = draft.trim();
    if (!question || isLoading) return;

    const history = messages.slice(-8);
    setDraft('');
    void requestAnswer(question, history, true);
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
          <header className="flex shrink-0 items-center justify-between gap-3 bg-blue-700 px-4 py-3.5 text-white">
            <div className="flex min-w-0 items-center gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-white/15">
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M8 10h8m-8 4h5m-8 6 1.7-3.4A8 8 0 1 1 20 12a8 8 0 0 1-8 8H5z" />
                </svg>
              </span>
              <div className="min-w-0">
                <h2 id="sanivox-chat-title" className="truncate text-sm font-bold">Sanivox data assistant</h2>
                <p className="mt-0.5 text-xs text-white/75">Ask about the synthetic dataset</p>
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
              Hi! I can help explore country scores, trends, and correlations. What would you like to know?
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
                  {message.content}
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
                  setDraft(question);
                  inputRef.current?.focus();
                }}
                className="shrink-0 whitespace-nowrap rounded-full border border-gray-200 bg-gray-50 px-3 py-1.5 text-left text-xs font-medium text-gray-600 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-800"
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
                  onClick={() => void requestAnswer(failedRequest.question, failedRequest.history, false)}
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
                ref={inputRef}
                rows={2}
                maxLength={1200}
                value={draft}
                onChange={event => setDraft(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about countries, trends, or metrics…"
                className="max-h-28 min-h-11 flex-1 resize-none rounded-2xl border border-gray-200 bg-gray-50 px-3.5 py-2.5 text-sm text-gray-800 outline-none transition placeholder:text-gray-400 focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
              />
              <button
                type="submit"
                disabled={!draft.trim() || isLoading}
                aria-label="Send question"
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-45"
              >
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="m5 12 14-7-4 14-3-6-7-1zm7 1 7-8" />
                </svg>
              </button>
            </div>
            <p className="mt-2 text-center text-[10px] leading-relaxed text-gray-500">
              Synthetic data only. Do not enter personal or patient information.
            </p>
          </form>
        </section>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          aria-label="Open Sanivox data assistant"
          className="flex h-14 items-center gap-2.5 rounded-full bg-blue-700 px-4 text-sm font-semibold text-white shadow-lg shadow-teal-950/25 transition hover:-translate-y-0.5 hover:bg-blue-800 focus:outline-none focus:ring-4 focus:ring-blue-200"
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
