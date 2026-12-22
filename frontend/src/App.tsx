import { useMemo, useRef, useState } from "react";
import { AskBox } from "./components/AskBox";
import { Cards, type CardKind } from "./components/Cards";
import { DaySlider, type Day } from "./components/DaySlider";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { BigText, Hero } from "./components/Hero";
import { PartProblem, RetryButton } from "./components/Notice";
import { Sheet } from "./components/Sheet";
import { SiteList } from "./components/SiteList";
import { WindMap } from "./components/WindMap";
import { CalmDetail } from "./details/CalmDetail";
import { PowerDetail } from "./details/PowerDetail";
import { LimitProblem } from "./details/LimitSlider";
import { SiteView } from "./details/SiteView";
import { StormDetail } from "./details/StormDetail";
import { WorkDetail } from "./details/WorkDetail";
import { useAsk } from "./hooks/useAsk";
import { useForecast, type Forecast } from "./hooks/useForecast";
import { usePrefs } from "./hooks/usePrefs";
import { longDay, speed } from "./lib/format";
import { showBetween } from "./lib/scroll";
import { DAY_OVER } from "./lib/words";

type Detail = { kind: CardKind } | { kind: "site"; id: string; fromWork: boolean };

const TITLES: Record<CardKind, string> = {
  power: "Wind power",
  work: "Work days",
  storms: "Storm watch",
  calm: "Calm spells",
};

/** The overview leads. If only that part failed, any other answer can still tell us the days. */
function daysFrom({ overview, power, sites }: Forecast): Day[] {
  return overview.data?.days ?? power.data?.days ?? sites.data?.sites[0]?.days ?? [];
}

export default function App() {
  const { unit, setUnit, limit, setLimit } = usePrefs();
  const forecast = useForecast(limit);
  const { overview, sites, power, storms, calm, retryAll } = forecast;
  const [picked, setPicked] = useState<string>();
  const [detail, setDetail] = useState<Detail | null>(null);

  const days = daysFrom(forecast);
  const start = overview.data?.days[0]?.work.over && days.length > 1 ? 1 : 0;
  const found = days.findIndex((d) => d.date === picked);
  const index = found >= 0 ? found : start;
  const day = days[index];
  const today = overview.data?.days.find((d) => d.date === day?.date);
  const setIndex = (i: number) => setPicked(days[i]?.date);

  const siteList = useMemo(() => sites.data?.sites ?? [], [sites.data]);
  const galeIds = today?.storms.site_ids ?? [];
  const level = today?.power.level ?? power.data?.days.find((d) => d.date === day?.date)?.level ?? "medium";
  const sky = today?.storms.level ? "storm" : level;
  const over = today?.work.over ?? false;
  const shownLimit = sites.data?.limit ?? limit;
  const openSite = (id: string, fromWork: boolean) => setDetail({ kind: "site", id, fromWork });

  // A newer forecast or a new day can change an answer, just like the unit and the limit.
  const ask = useAsk(limit, unit, `${overview.data?.built} ${days[0]?.date}`);
  const mapBox = useRef<HTMLDivElement>(null);
  const showDay = (date: string) => {
    setPicked(date);
    showBetween(mapBox.current!, "[data-day-bar]");
    mapBox.current?.focus({ preventScroll: true });
  };
  const askBox = (
    <AskBox
      ask={ask}
      days={days}
      sites={siteList}
      onShowDay={showDay}
      onOpenSite={(id, date) => {
        if (date) setPicked(date);
        openSite(id, false);
      }}
    />
  );

  // When a new limit does not get through, we keep the old answers and say which limit they use.
  const behind = [overview, sites].filter((p) => p.data && p.problem && p.data.limit !== limit);
  const limitProblem = behind.length > 0 && (
    <LimitProblem
      shown={behind[0]!.data!.limit}
      unit={unit}
      onRetry={() => behind.forEach((p) => p.retry())}
    />
  );

  const parts = [overview, sites, power, storms, calm];
  const busy = parts.some((p) => p.loading);
  const noDays = days.length === 0;
  const map = (
    <WindMap
      sites={siteList}
      date={day?.date}
      galeIds={galeIds}
      level={level}
      unit={unit}
      limit={shownLimit}
      over={over}
      onSite={(id) => openSite(id, false)}
    />
  );
  const layout =
    "flex flex-col gap-4 sm:gap-6 lg:grid lg:grid-cols-[minmax(0,1.12fr)_minmax(0,1fr)] lg:grid-rows-[auto_auto_1fr_auto] lg:gap-x-12";
  // The spot is as tall as the rows beside it. The map sticks inside it, so it stops above the site list.
  const mapSpot = "lg:col-start-2 lg:row-span-3 lg:row-start-1";
  const mapStick = "lg:sticky lg:top-6";

  let body;
  if (noDays && (overview.loading || !overview.problem)) {
    body = (
      <div className={layout}>
        <div role="status">
          <BigText>{overview.data ? "We have no forecast right now." : "Getting the forecast"}</BigText>
          {!overview.data && (
            <div className="waiting mt-6 grid gap-4" aria-hidden="true">
              <div className="h-28 rounded-[28px] bg-white/55" />
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="h-44 rounded-[28px] bg-white/55" />
                <div className="hidden h-44 rounded-[28px] bg-white/55 sm:block" />
              </div>
            </div>
          )}
        </div>
        <div className={mapSpot}>
          <div className={mapStick}>{map}</div>
        </div>
      </div>
    );
  } else if (noDays) {
    const none = overview.problem === "none";
    body = (
      <div className={layout}>
        <div role="alert">
          <BigText>{none ? "We have no forecast right now." : "We can't reach the forecast."}</BigText>
          <p className="mt-4 mb-5 max-w-md text-xl">
            {none
              ? "A new one comes twice a day. Please look again a little later."
              : "Check your internet connection, then try again."}
          </p>
          <RetryButton onRetry={retryAll} busy={busy} />
        </div>
        <div className={mapSpot}>
          <div className={mapStick}>{map}</div>
        </div>
      </div>
    );
  } else {
    body = (
      <div className={layout}>
        <div className="lg:pt-4">
          {overview.data ? (
            <Hero overview={overview.data}>{askBox}</Hero>
          ) : (
            <>
              <BigText>The wind this week</BigText>
              {askBox}
              <div className="mt-5">
                <PartProblem problem={overview.problem} busy={overview.loading} onRetry={overview.retry} />
              </div>
            </>
          )}
        </div>
        <div className={mapSpot}>
          <div
            ref={mapBox}
            role="group"
            tabIndex={-1}
            aria-label={`Map for ${longDay(day!.date)}`}
            className={`rounded-[28px] ${mapStick}`}
          >
            {map}
          </div>
        </div>
        <DaySlider days={days} index={index} onIndex={setIndex} />
        <section aria-label="The forecast for the chosen day">
          {today ? (
            <Cards day={today} onOpen={(kind) => setDetail({ kind })} />
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {(["power", "work", "storms", "calm"] as const).map((kind) => (
                <button
                  key={kind}
                  type="button"
                  aria-haspopup="dialog"
                  onClick={() => setDetail({ kind })}
                  className="flex min-h-20 items-center justify-between rounded-[28px] bg-white p-5 text-left text-xl font-bold"
                >
                  {TITLES[kind]}
                  <span className="text-base font-semibold underline underline-offset-4">See more</span>
                </button>
              ))}
            </div>
          )}
        </section>

        <section aria-labelledby="sites-title" className="mt-6 lg:col-span-2 lg:row-start-4">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-1">
            <div>
              <h2 id="sites-title" className="text-3xl font-bold tracking-tight">
                Every site
              </h2>
              <p className="text-lg text-soft">{sites.data?.note ?? overview.data?.work_note}</p>
              {over && <p className="text-lg font-semibold">{DAY_OVER}</p>}
            </div>
            <button
              type="button"
              aria-haspopup="dialog"
              className="pill bg-ink text-white"
              onClick={() => setDetail({ kind: "work" })}
            >
              My limit is {speed(limit, unit)}. Change it
            </button>
          </div>
          {limitProblem && <div className="mb-4">{limitProblem}</div>}
          {sites.data ? (
            <SiteList
              sites={siteList}
              date={day!.date}
              unit={unit}
              limit={shownLimit}
              galeIds={galeIds}
              onSite={(id) => openSite(id, false)}
              columns="sm:grid-cols-2 lg:grid-cols-3"
            />
          ) : (
            <PartProblem problem={sites.problem} busy={sites.loading} onRetry={sites.retry} />
          )}
        </section>
      </div>
    );
  }

  const site = detail?.kind === "site" ? siteList.find((s) => s.id === detail.id) : undefined;

  return (
    <div className="sky min-h-dvh" data-sky={noDays ? "medium" : sky}>
      <div className="mx-auto max-w-[80rem] px-4 sm:px-8">
        <Header unit={unit} onUnit={setUnit} />
        <main>{body}</main>
        <Footer built={overview.data?.built} />
      </div>

      {detail && day && (detail.kind !== "site" || site) && (
        <Sheet
          title={detail.kind === "site" ? site!.name : TITLES[detail.kind]}
          viewKey={detail.kind === "site" ? detail.id : detail.kind}
          onClose={() => setDetail(null)}
          onBack={detail.kind === "site" && detail.fromWork ? () => setDetail({ kind: "work" }) : undefined}
        >
          {detail.kind === "power" && <PowerDetail power={power} date={day.date} />}
          {detail.kind === "work" && (
            <WorkDetail
              sites={sites}
              today={today}
              days={days}
              index={index}
              onIndex={setIndex}
              limit={limit}
              onLimit={setLimit}
              unit={unit}
              workNote={overview.data?.work_note}
              limitProblem={limitProblem}
              onSite={(id) => openSite(id, true)}
            />
          )}
          {detail.kind === "storms" && <StormDetail storms={storms} unit={unit} />}
          {detail.kind === "calm" && <CalmDetail calm={calm} />}
          {detail.kind === "site" && site && sites.data && (
            <SiteView
              key={site.id}
              site={site}
              note={sites.data.note}
              days={days}
              index={index}
              onIndex={setIndex}
              limit={sites.data.limit}
              unit={unit}
              gale={galeIds.includes(site.id)}
              over={over}
              onChangeLimit={() => setDetail({ kind: "work" })}
            />
          )}
        </Sheet>
      )}
    </div>
  );
}
