import type { RefObject } from "react";
import type { PowerSitesState } from "../hooks/usePowerSites";
import { KIND_WORDS, KINDS } from "../lib/powerSites";
import { RetryButton } from "./Notice";
import { KindMark } from "./PowerLayer";

const LIST =
  "https://www.gov.uk/government/publications/renewable-energy-planning-database-quarterly-extract";
const LICENCE = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/";

/** The words the licence asks for. The month comes from the list, so it is there once the list is loaded. */
export function PowerCredit({ published }: { published?: string }) {
  return (
    <>
      Contains public sector information licensed under the{" "}
      <a className="link" href={LICENCE}>
        Open Government Licence v3.0
      </a>
      . It comes from the{" "}
      <a className="link" href={LIST}>
        Renewable Energy Planning Database
      </a>
      {published && `, ${published}`}.
    </>
  );
}

const PILL = "pill px-3! text-[0.9rem] whitespace-nowrap";

interface SwitchProps {
  on: boolean;
  onToggle: () => void;
  ref: RefObject<HTMLButtonElement | null>;
}

/** Turns the small marks on and off. The words change, so they always say what a press does. */
export function PowerSwitch({ on, onToggle, ref }: SwitchProps) {
  return (
    <button ref={ref} type="button" onClick={onToggle} className={`${PILL} bg-white/80 hover:bg-white`}>
      {on ? "Hide these sites" : "Show wind and hydro sites"}
    </button>
  );
}

interface NotesProps {
  on: boolean;
  list: PowerSitesState;
  onList: () => void;
  listButton: RefObject<HTMLButtonElement | null>;
}

/** What the small marks mean and where they come from, or why they are not here. */
export function PowerNotes({ on, list, onList, listButton }: NotesProps) {
  const { data, failed, loading, retry } = list;
  const ready = on && data !== undefined;
  return (
    <>
      <p role="status" className={on && loading && !failed ? "mt-1.5" : "sr-only"}>
        {on &&
          !failed &&
          (loading ? "Getting the sites" : ready && "The sites are on the map and in the list.")}
      </p>
      {on && failed && !data && (
        <div role="alert" className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2 text-ink">
          <p>We could not load the wind and hydro sites.</p>
          <RetryButton onRetry={retry} busy={loading} />
        </div>
      )}
      {ready && (
        <div className="text-[0.9rem] leading-snug">
          <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1">
            <ul className="contents font-medium text-ink" role="list" aria-label="What the small marks mean">
              {KINDS.map((kind) => (
                <li key={kind} className="flex items-center gap-1">
                  <KindMark kind={kind} />
                  {KIND_WORDS[kind]}
                </li>
              ))}
            </ul>
            <button
              ref={listButton}
              type="button"
              aria-haspopup="dialog"
              onClick={onList}
              className={`${PILL} bg-ink text-white`}
            >
              See the list
            </button>
          </div>
          <p className="mt-1.5">
            The small marks show places only. They have no forecast. Some wind farms at sea are not shown in
            exactly the right place. The list misses some older hydro stations.
          </p>
          <p className="mt-1">
            <PowerCredit published={data.published} />
          </p>
        </div>
      )}
    </>
  );
}
