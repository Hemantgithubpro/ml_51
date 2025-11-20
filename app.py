import streamlit as st
import joblib
import numpy as np
import pandas as pd

bundle = joblib.load("model.pkl")
gbc_personal = bundle["personalized_model"]
gbc_trending = bundle["trending_model"]
vid_enc = bundle["visitorid_encoder"]
iid_enc = bundle["itemid_encoder"]
event_enc = bundle["event_encoder"]
trending_df = bundle["trending_items"]
visitor_item_map = bundle["visitor_item_map"]

st.title("Recommendation Demo")

visitor_original = st.number_input("Enter Visitor ID (original)", step=1)

if st.button("Generate Recommendations"):
    if visitor_original not in vid_enc.classes_:
        st.error("Visitor ID not found.")
    else:
        visitor_encoded = vid_enc.transform([visitor_original])[0]
        interacted = set(visitor_item_map.get(visitor_encoded, []))
        all_items_encoded = iid_enc.transform(iid_enc.classes_)
        uninteracted = np.setdiff1d(all_items_encoded, list(interacted))

        if len(uninteracted) == 0:
            st.warning("No personalized candidates; showing trending only.")
        else:
            predict_df = pd.DataFrame({
                "visitorid": [visitor_encoded] * len(uninteracted),
                "itemid": uninteracted
            })
            txn_idx = np.where(event_enc.classes_ == "transaction")[0][0]
            probs = gbc_personal.predict_proba(predict_df)[:, txn_idx]
            predict_df["transaction_probability"] = probs
            top_personal = (
                predict_df.sort_values("transaction_probability", ascending=False)
                .head(10)
            )
            top_personal["itemid_original"] = iid_enc.inverse_transform(top_personal["itemid"])
            st.subheader("Top 10 Personalized")
            st.dataframe(top_personal[["itemid_original", "transaction_probability"]])

        # Trending (already encoded)
        trending_df["itemid_original"] = iid_enc.inverse_transform(trending_df["itemid"])
        st.subheader("Top Trending (sample)")
        st.dataframe(trending_df.head(10)[["itemid_original", "popularity_score"]])