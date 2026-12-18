from datetime import date, timedelta
import logging
import sys
import pandas as pd
import yfinance as yf

logging.getLogger("yfinance").setLevel(logging.CRITICAL)


def fetch_yahoo_ohlc(
    ticker: str, start_date: date, end_date: date
) -> pd.DataFrame:
  try:
    df = yf.download(
        ticker,
        start=start_date.isoformat(),
        end=end_date.isoformat(),
        interval="1d",
        auto_adjust=False,
        multi_level_index=False,
        progress=False,
        timeout=10,
    )
  except Exception:
    sys.exit(1)

  if df.empty or "Date" not in df.reset_index().columns:
    return pd.DataFrame(columns=["date", "open", "high", "low", "close"])

  df = df.reset_index()
  df["date"] = pd.to_datetime(df["Date"]).dt.date
  df = df[["date", "Open", "High", "Low", "Close"]].rename(
      columns={
          "Open": "open",
          "High": "high",
          "Low": "low",
          "Close": "close",
      }
  )

  return df


if __name__ == "__main__":
  today = date.today()
  output_file = "gpw_companies.xlsx"

  tickers = {
      "CDR.WA": "CDR",
      "11B.WA": "11B",
      "KGH.WA": "KGH",
      "LPP.WA": "LPP",
      "CCC.WA": "CCC",
      "KTY.WA": "KTY",
      "AMC.WA": "AMC",
      "ACP.WA": "ACP",
  }

  existing_sheets = pd.read_excel(output_file, sheet_name=None)
  updated = False

  for ticker, sheet_name in tickers.items():
    if sheet_name not in existing_sheets:
      continue

    existing_df = existing_sheets[sheet_name]
    existing_df["date"] = pd.to_datetime(existing_df["date"]).dt.date
    start_date = existing_df["date"].max() + timedelta(days=1)

    if start_date <= today:
      new_df = fetch_yahoo_ohlc(ticker, start_date, today + timedelta(days=1))

      if not new_df.empty:
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)
        combined_df = combined_df.drop_duplicates(
            subset=["date"], keep="last"
        ).sort_values("date", ascending=False)

        existing_sheets[sheet_name] = combined_df
        updated = True

  if updated:
    with pd.ExcelWriter(output_file) as writer:
      for sheet_name, df in existing_sheets.items():
        df.to_excel(writer, index=False, sheet_name=sheet_name)
