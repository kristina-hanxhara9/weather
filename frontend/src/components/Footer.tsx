import { updatedText } from "../lib/format";
import { PowerCredit } from "./PowerPanel";

const DOI = "https://doi.org/10.1175/BAMS-D-24-0057.1";

export function Footer({ built }: { built: string | undefined }) {
  return (
    <footer className="mt-14 grid gap-x-10 gap-y-5 border-t-2 border-white/80 pt-7 pb-10 text-base text-soft md:grid-cols-[1fr_2fr]">
      <div>
        <p className="text-xl font-bold text-ink">Demo only</p>
        <p className="mt-1">
          The forecast comes from public Microsoft Aurora files shared by{" "}
          <a className="link" href="https://noaa-oar-mlwp-data.s3.amazonaws.com/index.html">
            NOAA
          </a>
          , the US weather agency.
        </p>
        {built && <p className="mt-1 font-medium text-ink">{updatedText(built)}</p>}
        <p className="mt-1">Times are UK times.</p>
      </div>
      <ul className="grid gap-2">
        <li>
          <a className="link" href="https://github.com/microsoft/aurora">
            Aurora
          </a>{" "}
          by Microsoft Research. Code and weights are open under the MIT licence.
        </li>
        <li>
          Forecast files from the NOAA and CIRA archive. Radford et al. 2025, Bulletin of the American
          Meteorological Society,{" "}
          <a className="link break-all" href={DOI}>
            {DOI}
          </a>
        </li>
        <li>
          Map data by{" "}
          <a className="link" href="https://www.openstreetmap.org/copyright">
            OpenStreetMap contributors
          </a>
          , tiles by{" "}
          <a className="link" href="https://openfreemap.org">
            OpenFreeMap
          </a>
          . Coastline from{" "}
          <a className="link" href="https://www.naturalearthdata.com">
            Natural Earth
          </a>
          .
        </li>
        <li>
          Contains{" "}
          <a className="link" href="https://www.elexon.co.uk">
            BMRS data
          </a>{" "}
          © Elexon Limited copyright and database right 2026
        </li>
        <li>
          Wind and hydro sites. <PowerCredit />
        </li>
        <li className="font-medium text-ink">
          Not connected to or approved by Microsoft, NOAA or any wind farm owner.
        </li>
      </ul>
    </footer>
  );
}
