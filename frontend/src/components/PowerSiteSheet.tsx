import { useDeferredValue, useMemo, useRef, useState } from "react";
import { KIND_WORDS, KINDS, matcher } from "../lib/powerSites";
import type { PowerSite, PowerSiteKind } from "../types";
import { Icon } from "./icons";
import { KindMark } from "./PowerLayer";
import { Sheet } from "./Sheet";

interface Props {
  sites: PowerSite[];
  /** Called after the sheet has closed, with the place in the list or null. */
  onClose: (chosen: number | null) => void;
}

/** The same places as the small marks, as names. This is the way in for a keyboard or a screen reader. */
export function PowerSiteSheet({ sites, onClose }: Props) {
  const [text, setText] = useState("");
  const [open, setOpen] = useState<PowerSiteKind | null>(null);
  const search = useDeferredValue(text.trim());
  const chosen = useRef<number | null>(null);

  const groups = useMemo(() => {
    const fits = matcher(search);
    const all = sites.map((site, index) => ({ site, index }));
    return KINDS.map((kind) => ({ kind, rows: all.filter((r) => r.site.kind === kind && fits(r.site)) }));
  }, [sites, search]);
  const found = groups.some((g) => g.rows.length > 0);

  // Closing the dialog first lets the browser give focus back before the map takes it.
  const choose = (index: number, dialog: HTMLDialogElement | null) => {
    chosen.current = index;
    dialog?.close();
  };

  return (
    <Sheet title="Wind and hydro sites" viewKey="power-sites" onClose={() => onClose(chosen.current)}>
      <p className="text-lg text-soft">Choose a name to see it on the map.</p>
      <label htmlFor="power-search" className="mt-4 block font-semibold">
        Search by name
      </label>
      <input
        id="power-search"
        type="search"
        value={text}
        maxLength={80}
        autoComplete="off"
        spellCheck={false}
        enterKeyHint="search"
        onChange={(e) => setText(e.target.value)}
        className="mt-1.5 h-13 w-full rounded-full border-2 border-[#6b8794] bg-white px-5 text-lg font-medium"
      />
      <p role="status" className={search && !found ? "mt-5 text-lg" : "sr-only"}>
        {search && (found ? "The names that match are below." : "We found no site with that name.")}
      </p>

      <div className="mt-5 grid gap-3">
        {groups.map(({ kind, rows }) => {
          if (search && rows.length === 0) return null;
          const title = (
            <>
              <KindMark kind={kind} size={24} />
              <span className="flex-1">{KIND_WORDS[kind]}</span>
            </>
          );
          const unfolded = search !== "" || open === kind;
          return (
            <section key={kind} aria-label={KIND_WORDS[kind]}>
              <h3 className="text-xl font-bold">
                {search ? (
                  <span className="flex min-h-11 items-center gap-3">{title}</span>
                ) : (
                  <button
                    type="button"
                    aria-expanded={unfolded}
                    onClick={() => setOpen(unfolded ? null : kind)}
                    className="flex min-h-15 w-full scroll-mt-24 items-center gap-3 rounded-2xl bg-mist px-4 text-left hover:bg-line"
                  >
                    {title}
                    <span className={unfolded ? "-rotate-90" : "rotate-90"}>{Icon.next}</span>
                  </button>
                )}
              </h3>
              {unfolded && (
                <ul className="mt-1">
                  {rows.map(({ site, index }) => (
                    // Rows out of sight are not drawn until you scroll to them, so the long list opens quickly.
                    <li key={index} className="[contain-intrinsic-size:auto_3rem] [content-visibility:auto]">
                      <button
                        type="button"
                        onClick={(e) => choose(index, e.currentTarget.closest("dialog"))}
                        className="min-h-12 w-full scroll-mt-24 rounded-xl px-4 py-2 text-left text-lg leading-snug wrap-anywhere -outline-offset-3! hover:bg-mist focus-visible:bg-mist"
                      >
                        {site.name}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </div>
    </Sheet>
  );
}
