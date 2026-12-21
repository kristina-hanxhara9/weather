import { useEffect, useRef, type KeyboardEvent, type ReactNode } from "react";
import { Icon } from "./icons";

interface Props {
  title: string;
  /** Changes when the sheet shows something else, so the new title is read out. */
  viewKey: string;
  onClose: () => void;
  onBack?: () => void;
  children: ReactNode;
}

const FOCUSABLE = "a[href], button:not([disabled]), input:not([disabled]), summary, [tabindex='0']";

/** A dialog that rises from the bottom on a phone and sits in the middle on a bigger screen. */
export function Sheet({ title, viewKey, onClose, onBack, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  // The browser gives focus back to whatever opened the dialog, as long as we close it before removing it.
  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
    // Hold the page still behind the dialog, and leave room for the scroll bar so nothing jumps.
    const page = document.documentElement;
    const bar = innerWidth - page.clientWidth;
    page.style.overflow = "hidden";
    page.style.paddingRight = `${bar}px`;
    return () => {
      page.style.overflow = "";
      page.style.paddingRight = "";
    };
  }, []);
  useEffect(() => {
    dialog.current?.scrollTo(0, 0);
    heading.current?.focus();
  }, [viewKey]);

  const close = () => dialog.current?.close();

  const keepFocusInside = (e: KeyboardEvent<HTMLDialogElement>) => {
    if (e.key !== "Tab") return;
    const all = [...e.currentTarget.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((el) => el.offsetParent);
    const first = all[0];
    const last = all.at(-1);
    const now = document.activeElement;
    if (e.shiftKey && (now === first || now === heading.current)) {
      e.preventDefault();
      last?.focus();
    } else if (!e.shiftKey && now === last) {
      e.preventDefault();
      first?.focus();
    }
  };

  return (
    <dialog
      ref={dialog}
      className="sheet"
      aria-labelledby="sheet-title"
      onClose={onClose}
      onKeyDown={keepFocusInside}
      onClick={(e) => e.target === e.currentTarget && close()}
    >
      <div className="sticky top-0 z-10 flex items-center gap-2 bg-white px-4 py-3 sm:px-7 sm:pt-5">
        {onBack && (
          <button
            type="button"
            aria-label="Back"
            onClick={onBack}
            className="-ml-2 grid size-11 shrink-0 place-items-center rounded-full hover:bg-mist"
          >
            {Icon.back}
          </button>
        )}
        <h2
          ref={heading}
          id="sheet-title"
          tabIndex={-1}
          className="min-w-0 flex-1 text-[1.7rem] leading-tight font-bold tracking-tight"
        >
          {title}
        </h2>
        <button
          type="button"
          aria-label="Close"
          onClick={close}
          className="grid size-11 shrink-0 place-items-center rounded-full bg-mist hover:bg-line"
        >
          {Icon.close}
        </button>
      </div>
      <div className="px-4 pb-8 sm:px-7">{children}</div>
    </dialog>
  );
}
