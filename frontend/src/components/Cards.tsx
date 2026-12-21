import type { ReactNode } from "react";
import type { OverviewDay } from "../types";
import { gigawatts } from "../lib/format";
import { TOO_FAR } from "../lib/words";
import { Confidence } from "./Confidence";
import { HardHat, StillWater, StormSky, Turbine } from "./pictures";
import { PowerBar } from "./PowerBar";

export type CardKind = "power" | "work" | "storms" | "calm";

interface CardProps {
  title: string;
  headline: string;
  day: OverviewDay;
  picture: ReactNode;
  dark?: boolean;
  onOpen: () => void;
  children?: ReactNode;
}

function Card({ title, headline, day, picture, dark = false, onOpen, children }: CardProps) {
  const hint = day.confidence === "hint";
  const look = dark
    ? hint
      ? "bg-[#4d5b7a] text-white"
      : "bg-dusk text-white"
    : hint
      ? "bg-white/45 text-soft outline-2 -outline-offset-2 outline-dashed outline-[#9fbcc6]"
      : "bg-white text-ink";
  return (
    <article
      className={`relative flex min-h-38 sm:min-h-44 flex-col rounded-[28px] p-5 ${look} has-[button:hover]:shadow-[0_6px_28px_rgb(15_49_66/0.16)] has-focus-visible:outline-3 has-focus-visible:outline-offset-3 has-focus-visible:outline-ink has-focus-visible:outline-solid`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className={`font-medium ${dark ? "text-white/85" : "text-soft"}`}>{title}</p>
          <h3 className="mt-0.5 text-[1.45rem] leading-[1.15] font-bold tracking-tight text-balance">
            <button
              type="button"
              aria-haspopup="dialog"
              onClick={onOpen}
              className="text-left outline-none after:absolute after:inset-0 after:rounded-[28px]"
            >
              {headline}
            </button>
          </h3>
        </div>
        <div className={`-mt-1 -mr-1 size-18 shrink-0 ${hint ? "opacity-55" : ""}`}>{picture}</div>
      </div>
      {children}
      <div className="mt-auto flex items-end justify-between pt-3">
        <Confidence level={day.confidence} />
        <span className="font-semibold underline decoration-1 underline-offset-4" aria-hidden="true">
          See more
        </span>
      </div>
    </article>
  );
}

export function Cards({ day, onOpen }: { day: OverviewDay; onOpen: (kind: CardKind) => void }) {
  const { power, work, storms, calm } = day;
  const card = (kind: CardKind) => ({ day, onOpen: () => onOpen(kind) });
  return (
    <div className="grid gap-3 sm:grid-cols-2 sm:gap-4">
      <Card
        {...card("power")}
        title="Wind power"
        headline={power.headline}
        picture={<Turbine level={power.level} className="size-full" />}
      >
        <p className={power.gw === null ? "mt-1 text-base" : "mt-1 text-xl font-semibold"}>
          {power.gw === null ? TOO_FAR : gigawatts(power.gw, power.at_top)}
        </p>
        <div className="mt-2">
          <PowerBar level={power.level} gw={power.gw} confidence={day.confidence} />
        </div>
      </Card>
      <Card
        {...card("work")}
        title="Work days"
        headline={work.headline}
        picture={<HardHat className="size-full" />}
      />
      <Card
        {...card("storms")}
        title="Storm watch"
        headline={storms.headline}
        dark={storms.level !== null}
        picture={<StormSky level={storms.level} className="size-full" />}
      />
      <Card
        {...card("calm")}
        title="Calm spells"
        headline={calm.headline}
        picture={<StillWater kind={calm.kind} className="size-full" />}
      />
    </div>
  );
}
