---
name: aurora-data
description: Facts about the public Aurora forecast files and how to read them cheaply. Use when working on pipeline code or when forecast numbers look wrong.
user-invocable: false
---

- Files are in the NOAA public bucket. No account is needed. The address pattern and tested reader are in PROJECT_PLAN.md sections 2 and 5.
- New runs start at 00 and 12 UTC and usually appear about 8 hours later.
- Each file is about 4.7 GB. Read fields over the web with h5py and fsspec. Never save the file.
- Each field is stored one whole world map per time step. Reading the UK costs the same as reading the world for that step, so do not split it into many small reads.
- Latitude goes from north to south. Longitude is 0 to 359.75, so the UK needs two slices joined together.
- Wind is an average over a square of about 28 km. There are no gusts and no waves.
- Times are seconds since 1970 in UTC.

When numbers look wrong, check in this order. The latitude direction, the longitude join, Kelvin or Celsius, the UTC time, then the turbine curve.

Quick sense check for the UK. Wind at 10 metres is usually from 0 to 25 m/s. Temperature is usually from -10 to 35 C. UK wind power stays from 0 to 18 GW.
