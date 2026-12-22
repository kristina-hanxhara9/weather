import { useEffect, useRef, useState, type FormEvent } from "react";
import type { Ask, Reply } from "../hooks/useAsk";
import { useMedia } from "../hooks/useMedia";
import { longDay, nearName, weekdayOf } from "../lib/format";
import type { Site } from "../types";
import { Confidence } from "./Confidence";
import type { Day } from "./DaySlider";
import { Icon } from "./icons";

const LABEL = "Ask about the wind";
// It has to fit next to the button on a 360 pixel phone.
const PLACEHOLDER = "Type your own question";
const EXAMPLES = [
  // First, so a phone shows it without scrolling the row.
  "What can I ask?",
  "Can we work at Hornsea tomorrow?",
  "How much wind power will the UK make tomorrow?",
  "Is a storm coming?",
];
const MAX_LENGTH = 300;

interface Props {
  ask: Ask;
  days: Day[];
  sites: Site[];
  onShowDay: (date: string) => void;
  onOpenSite: (id: string, date: string | undefined) => void;
}

/** "tomorrow" or "Thursday". From the eighth day on, the date is there too, as in the answers. */
function dayWords(days: Day[], date: string) {
  const near = nearName(date);
  if (near) return near.toLowerCase();
  return days.findIndex((d) => d.date === date) < 7 ? weekdayOf(date) : longDay(date);
}

export function AskBox({ ask, days, sites, onShowDay, onOpenSite }: Props) {
  const { reply, waiting, quiet } = ask;
  const [text, setText] = useState("");
  const form = useRef<HTMLFormElement>(null);
  const input = useRef<HTMLInputElement>(null);

  // Used when the thing that had focus goes away. On a touch screen the box itself takes it,
  // because the text field would open the keyboard on top of the answer.
  const touch = useMedia("(pointer: coarse)");
  const restFocus = () => (touch ? form : input).current?.focus({ preventScroll: true });

  const fromExample = useRef(false);
  const askExample = (question: string) => {
    fromExample.current = true;
    ask.ask(question);
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return input.current?.focus();
    ask.ask(text);
    if (touch) restFocus();
  };
  const askAgain = (question: string) => {
    ask.ask(question);
    restFocus();
  };
  const clear = () => {
    ask.clear();
    setText("");
    restFocus();
  };

  // An answered question moves from the field to the card. One we did not understand stays, ready to fix.
  useEffect(() => {
    if (reply?.answer?.understood) setText((t) => (t.trim() === reply.question ? "" : t));
  }, [reply]);

  // An answer with its own suggestions takes the examples away, and the focus with them.
  useEffect(() => {
    if (fromExample.current && reply?.answer?.suggestions.length && document.activeElement === document.body)
      restFocus();
    fromExample.current = false;
  }, [reply]);

  const answer = reply?.answer;
  const open = reply !== null || waiting !== null;
  const suggestions = answer?.suggestions ?? [];
  const site = answer?.place && sites.find((s) => s.id === answer.place!.id);
  const day = answer?.date && days.some((d) => d.date === answer.date) ? answer.date : undefined;
  const hint = answer?.confidence === "hint";

  return (
    <div className="mt-3 sm:mt-5">
      <form
        ref={form}
        tabIndex={-1}
        aria-label={LABEL}
        onSubmit={submit}
        className="flex h-13 items-center gap-1 rounded-full bg-white p-1 shadow-[0_4px_24px_rgb(15_49_66/0.14)] outline-none has-[input:focus-visible]:outline-3 has-[input:focus-visible]:outline-offset-3 has-[input:focus-visible]:outline-ink sm:h-16 sm:p-2"
      >
        <label htmlFor="question" className="sr-only">
          {LABEL}
        </label>
        <input
          ref={input}
          id="question"
          type="text"
          placeholder={PLACEHOLDER}
          maxLength={MAX_LENGTH}
          autoComplete="off"
          enterKeyHint="send"
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="h-full min-w-0 flex-1 rounded-full bg-transparent pl-4 text-lg font-medium shadow-none! outline-none! placeholder:text-soft placeholder:opacity-100 sm:pl-5 sm:text-xl"
        />
        <button
          type="submit"
          className="grid h-full min-w-17 place-items-center rounded-full bg-ink px-4 text-lg font-semibold text-white sm:min-w-20"
        >
          {waiting !== null && !quiet ? <Turning /> : "Ask"}
        </button>
      </form>

      {suggestions.length === 0 && (
        <ul
          aria-label="Questions to try"
          className="-mx-4 flex snap-x scroll-px-4 gap-2 overflow-x-auto px-4 pt-2.5 pb-2 [scrollbar-width:none] sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0 sm:pb-0"
        >
          {EXAMPLES.map((question) => (
            <li key={question} className="flex max-w-[calc(100vw-5rem)] shrink-0 snap-start sm:max-w-none">
              <button
                type="button"
                onClick={() => askExample(question)}
                // The browser leaves a half seen example where it is. A tap must not move the row, only the keyboard.
                onFocus={({ currentTarget: chip }) => {
                  if (chip.matches(":focus-visible"))
                    chip.scrollIntoView({ block: "nearest", inline: "nearest" });
                }}
                className="min-h-11 rounded-[24px] bg-white/55 px-3.5 py-1 text-left text-[0.93rem] leading-snug font-medium hover:bg-white sm:px-4 sm:text-base sm:whitespace-nowrap"
              >
                {question}
              </button>
            </li>
          ))}
        </ul>
      )}

      <div
        aria-busy={waiting !== null}
        className={
          open
            ? `relative mt-2.5 rounded-[28px] p-4 sm:mt-3 sm:p-6 ${hint ? "bg-white/70 outline-2 -outline-offset-2 outline-dashed outline-[#9fbcc6]" : "bg-white"}`
            : ""
        }
      >
        {open && (
          <>
            <p
              dir="auto"
              className="line-clamp-3 min-h-6 pr-9 text-[0.9rem] font-medium wrap-anywhere text-soft sm:text-base"
            >
              {reply?.question ?? waiting}
            </p>
            <button
              type="button"
              aria-label="Clear the answer"
              title="Clear the answer"
              onClick={clear}
              className="absolute top-1.5 right-1.5 grid size-11 place-items-center rounded-full hover:bg-mist sm:top-3 sm:right-3"
            >
              {Icon.close}
            </button>
          </>
        )}
        <div className={waiting !== null && reply ? "opacity-50" : ""}>
          {/* Always here, so a screen reader hears each new answer once. It stays silent when we ask again by ourselves. */}
          <div aria-live={quiet ? "off" : "polite"} aria-atomic="true">
            {reply && <Words key={reply.id} reply={reply} />}
          </div>
          {!reply && waiting !== null && <Thinking />}

          {reply?.trouble?.canRetry && (
            <button
              type="button"
              className="pill mt-4 bg-ink text-white"
              onClick={() => askAgain(reply.question)}
            >
              Try again
            </button>
          )}
          {suggestions.length > 0 && (
            <ul aria-label="Questions to try" className="mt-4 grid justify-items-start gap-2">
              {suggestions.map((question) => (
                <li key={question}>
                  <button
                    type="button"
                    onClick={() => askAgain(question)}
                    className="min-h-11 rounded-[22px] bg-mist px-3.5 py-2 text-left text-[0.95rem] leading-snug font-medium hover:bg-line sm:px-4 sm:text-[1.05rem]"
                  >
                    {question}
                  </button>
                </li>
              ))}
            </ul>
          )}
          {answer && (day || site) && (
            <div className="mt-4 flex flex-wrap gap-2">
              {day && (
                <button type="button" className="pill bg-ink text-white" onClick={() => onShowDay(day)}>
                  Show {dayWords(days, day)} on the map
                </button>
              )}
              {site && (
                <button
                  type="button"
                  aria-haspopup="dialog"
                  className="pill bg-mist hover:bg-line"
                  onClick={() => onOpenSite(site.id, day)}
                >
                  See more about {site.name}
                </button>
              )}
            </div>
          )}
        </div>
      </div>
      <SlowNews waiting={waiting !== null && !quiet} />
    </div>
  );
}

/** Keeps a number and its unit on the same line. */
const joined = (text: string) => text.replace(/(\d) (?=mph|km\/h|m\/s|GW)/g, "$1\u00a0");

function Words({ reply: { answer, trouble } }: { reply: Reply }) {
  const reason = answer?.reason ?? trouble?.reason;
  return (
    <>
      <p className="mt-1 text-[1.5rem] leading-[1.12] font-bold tracking-tight text-balance sm:text-[1.9rem]">
        {joined(answer?.answer ?? trouble?.text ?? "")}
      </p>
      {reason && <p className="mt-1.5 text-[1.05rem] leading-snug sm:mt-2 sm:text-lg">{joined(reason)}</p>}
      {answer?.confidence && (
        <p className="mt-2 sm:mt-2.5">
          <span className="sr-only">How sure we are. </span>
          <Confidence level={answer.confidence} />
        </p>
      )}
      {answer?.note && <p className="mt-2.5 text-base leading-snug text-soft">{answer.note}</p>}
    </>
  );
}

/** Holds the place of the first answer. */
function Thinking() {
  return (
    <div className="min-h-44">
      <p className="mt-1 text-[1.5rem] leading-[1.12] font-bold tracking-tight sm:text-[1.9rem]">
        Looking at the forecast
      </p>
      <div className="waiting mt-4 grid gap-3" aria-hidden="true">
        <div className="h-4 w-11/12 rounded-full bg-mist" />
        <div className="h-4 w-7/12 rounded-full bg-mist" />
        <div className="h-4 w-4/12 rounded-full bg-mist" />
      </div>
    </div>
  );
}

function Turning() {
  return (
    <>
      <svg viewBox="0 0 24 24" width="24" height="24" fill="none" strokeWidth="3" aria-hidden="true">
        <circle cx="12" cy="12" r="9" stroke="#fff" opacity="0.35" />
        <path
          className="spin origin-center [--turn:0.9s]"
          d="M12 3a9 9 0 0 1 9 9"
          stroke="#fff"
          strokeLinecap="round"
        />
      </svg>
      <span className="sr-only">Ask</span>
    </>
  );
}

/** Tells a screen reader we are still busy, but only when the answer takes more than a moment. */
function SlowNews({ waiting }: { waiting: boolean }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    if (!waiting) return;
    const timer = setTimeout(() => setSlow(true), 1500);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [waiting]);
  return (
    <p role="status" className="sr-only">
      {slow ? "Looking at the forecast" : ""}
    </p>
  );
}
