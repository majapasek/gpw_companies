from datetime import date, timedelta
import pandas as pd
import requests


def fetch_nbp_range(
    currency_code: str, start_date: date, end_date: date
) -> pd.DataFrame:
  url = (
      f"https://api.nbp.pl/api/exchangerates/rates/a/{currency_code}/"
      f"{start_date.isoformat()}/{end_date.isoformat()}/?format=json"
  )

  response = requests.get(url)

  if response.status_code == 404:
    return pd.DataFrame(columns=["date", currency_code])

  response.raise_for_status()

  data = response.json()
  df = pd.DataFrame(data["rates"])
  df = df[["effectiveDate", "mid"]].rename(
      columns={"effectiveDate": "date", "mid": currency_code}
  )
  df["date"] = pd.to_datetime(df["date"]).dt.date

  return df


if __name__ == "__main__":
  today = date.today()
  output_file = f"nbp_rates.xlsx"

  existing_df = pd.read_excel(output_file, sheet_name="NBP rates")
  existing_df["date"] = pd.to_datetime(existing_df["date"]).dt.date
  start_date = existing_df["date"].max() + timedelta(days=1)

  if start_date <= today:
    eur_df = fetch_nbp_range("EUR", start_date, today)
    usd_df = fetch_nbp_range("USD", start_date, today)

    if not eur_df.empty or not usd_df.empty:
      new_rates_df = pd.merge(
          eur_df, usd_df, on="date", how="outer"
      ).sort_values("date")
      new_rates_df = new_rates_df.rename(
          columns={"EUR": "EUR/PLN", "USD": "USD/PLN"}
      )

      rates_df = pd.concat([existing_df, new_rates_df], ignore_index=True)
      rates_df = rates_df.drop_duplicates(
          subset=["date"], keep="last"
      ).sort_values("date", ascending=False)

      rates_df.to_excel(output_file, index=False, sheet_name="NBP rates")
