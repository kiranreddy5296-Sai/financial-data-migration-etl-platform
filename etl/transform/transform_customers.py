import pandas as pd


VALID_CUSTOMER_STATUSES = {
    "ACTIVE",
    "INACTIVE",
    "SUSPENDED",
    "CLOSED",
}


def transform_customers(df: pd.DataFrame):

    print("\nApplying customer migration rules...")

    working_df = df.copy()

    # ---------------------------------------------------------
    # Standardization
    # ---------------------------------------------------------

    working_df["first_name"] = (
        working_df["first_name"]
        .astype("string")
        .str.strip()
    )

    working_df["last_name"] = (
        working_df["last_name"]
        .astype("string")
        .str.strip()
    )

    working_df["email"] = (
        working_df["email"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    working_df["country_code"] = (
        working_df["country_code"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    working_df["customer_status"] = (
        working_df["customer_status"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # ---------------------------------------------------------
    # Rejection rules
    # ---------------------------------------------------------

    missing_id = working_df["customer_id"].isna()

    duplicate_id = (
        working_df["customer_id"].duplicated(keep=False)
        & working_df["customer_id"].notna()
    )

    invalid_country = (
        working_df["country_code"].isna()
        | (working_df["country_code"] == "")
        | (working_df["country_code"] == "XXX")
    )

    invalid_status = (
        working_df["customer_status"].isna()
        | ~working_df["customer_status"].isin(
            VALID_CUSTOMER_STATUSES
        )
    )

    reject_mask = (
        missing_id
        | duplicate_id
        | invalid_country
        | invalid_status
    )

    # ---------------------------------------------------------
    # Separate accepted and rejected records
    # ---------------------------------------------------------

    accepted_df = working_df.loc[~reject_mask].copy()
    rejected_df = working_df.loc[reject_mask].copy()

    # ---------------------------------------------------------
    # Build rejection information
    # ---------------------------------------------------------

    def get_rejection(row):

        reasons = []
        codes = []

        if pd.isna(row["customer_id"]):
            reasons.append("Missing customer ID")
            codes.append("MISSING_CUSTOMER_ID")

        elif duplicate_id.loc[row.name]:
            reasons.append("Duplicate customer ID")
            codes.append("DUPLICATE_CUSTOMER_ID")

        if (
            pd.isna(row["country_code"])
            or row["country_code"] == ""
            or row["country_code"] == "XXX"
        ):
            reasons.append("Invalid country code")
            codes.append("INVALID_COUNTRY_CODE")

        if (
            pd.isna(row["customer_status"])
            or row["customer_status"]
            not in VALID_CUSTOMER_STATUSES
        ):
            reasons.append("Invalid customer status")
            codes.append("INVALID_CUSTOMER_STATUS")

        return pd.Series(
            {
                "rejection_reason": "; ".join(reasons),
                "rejection_code": ";".join(codes),
            }
        )

    if not rejected_df.empty:

        rejection_details = rejected_df.apply(
            get_rejection,
            axis=1
        )

        rejected_df = pd.concat(
            [rejected_df, rejection_details],
            axis=1
        )

    # ---------------------------------------------------------
    # Migration summary
    # ---------------------------------------------------------

    print(f"Source records   : {len(working_df):,}")
    print(f"Accepted records : {len(accepted_df):,}")
    print(f"Rejected records : {len(rejected_df):,}")
    print(
        f"Missing emails   : "
        f"{working_df['email'].isna().sum():,} "
        "(warning only)"
    )

    return accepted_df, rejected_df