import streamlit as st
import joblib
import pandas as pd
import numpy as np
import tensorflow as tf

# --- Load Models and Encoders ---
@st.cache_resource
def load_all_artifacts():
    model_bundle = joblib.load("model.pkl")
    gbc_model = model_bundle["personalized_model"]
    visitorid_encoder = model_bundle["visitorid_encoder"]
    itemid_encoder = model_bundle["itemid_encoder"]
    event_encoder = model_bundle["event_encoder"]
    trending_compact = model_bundle["trending_items"]
    visitor_item_map = model_bundle["visitor_item_map"]
    
    return (gbc_model, visitorid_encoder, itemid_encoder, event_encoder,
            trending_compact, visitor_item_map)

gbc_model, visitorid_encoder, itemid_encoder, event_encoder, trending_compact, visitor_item_map = load_all_artifacts()

transaction_event_index = np.where(event_encoder.classes_ == 'transaction')[0][0]

def get_personalized_recommendations(selected_original_visitor_id, gbc_model, visitorid_encoder, itemid_encoder, event_encoder, visitor_item_map, num_recommendations=10):
    try:
        encoded_visitor_id = visitorid_encoder.transform([selected_original_visitor_id])[0]
    except ValueError:
        return pd.DataFrame({"Message": ["Visitor ID not found in our system. Please try a different one."]})

    interacted_items_encoded = visitor_item_map.get(encoded_visitor_id, [])

    all_items_encoded = itemid_encoder.transform(itemid_encoder.classes_)
    uninteracted_items_encoded = np.setdiff1d(all_items_encoded, interacted_items_encoded)

    if len(uninteracted_items_encoded) == 0:
        return pd.DataFrame({"Message": ["This visitor has interacted with all available items or no items to recommend." ]})

    predict_df_personalized = pd.DataFrame({
        'visitorid': [encoded_visitor_id] * len(uninteracted_items_encoded),
        'itemid': uninteracted_items_encoded
    })

    transaction_probabilities = gbc_model.predict_proba(predict_df_personalized[['visitorid', 'itemid']])[:, transaction_event_index]
    predict_df_personalized['transaction_probability'] = transaction_probabilities

    personalized_recommendations_df = predict_df_personalized.sort_values(
        by='transaction_probability', ascending=False
    ).head(num_recommendations)

    personalized_recommendations_df['itemid_original'] = itemid_encoder.inverse_transform(
        personalized_recommendations_df['itemid']
    )
    
    return personalized_recommendations_df[['itemid_original', 'transaction_probability']]

def get_trending_recommendations(trending_compact_df, itemid_encoder, num_recommendations=10):
    top_trending_items_df = trending_compact_df.head(num_recommendations).copy()
    top_trending_items_df['itemid_original'] = itemid_encoder.inverse_transform(top_trending_items_df['itemid'])
    return top_trending_items_df[['itemid_original', 'popularity_score']]

st.title("RetailRocket Recommendation System")

st.markdown('''
Welcome to the RetailRocket Recommendation System! This application provides two types of recommendations:
- **Personalized Recommendations**: Suggests items a specific user is most likely to 'purchase' (transaction event), based on their past interactions and similar users' behaviors.
- **Trending Recommendations**: Highlights globally popular items based on their overall activity (views, adds to cart, purchases).
''')

st.header("Personalized Recommendations")
st.markdown("Enter a visitor ID to get personalized item recommendations.")

example_original_visitor_id = visitorid_encoder.inverse_transform([82695])[0]

selected_visitor_id_str = st.text_input(f"Enter Visitor ID (e.g., {example_original_visitor_id}):", str(example_original_visitor_id))

num_personalized_recs = st.slider("Number of personalized recommendations:", min_value=1, max_value=20, value=10)

if st.button("Get Personalized Recommendations"):
    if selected_visitor_id_str:
        try:
            selected_original_visitor_id = int(selected_visitor_id_str)
            with st.spinner("Generating personalized recommendations..."):
                personalized_recs = get_personalized_recommendations(
                    selected_original_visitor_id, gbc_model, visitorid_encoder, itemid_encoder,
                    event_encoder, visitor_item_map, num_personalized_recs
                )
                if not personalized_recs.empty and "Message" not in personalized_recs.columns:
                    st.subheader(f"Top {num_personalized_recs} Personalized Recommendations for Visitor {selected_original_visitor_id}:")
                    st.dataframe(personalized_recs)
                else:
                    st.warning(personalized_recs["Message"].iloc[0])
        except ValueError:
            st.error("Invalid Visitor ID. Please enter a numerical ID.")
    else:
        st.warning("Please enter a Visitor ID.")

st.markdown("---")

st.header("Trending Recommendations")
st.markdown("Discover the most popular items across all users.")

num_trending_recs = st.slider("Number of trending recommendations:", min_value=1, max_value=20, value=10, key="trending_slider")

if st.button("Get Trending Recommendations", key="trending_button"):
    with st.spinner("Generating trending recommendations..."):
        trending_recs = get_trending_recommendations(trending_compact, itemid_encoder, num_trending_recs)
        st.subheader(f"Top {num_trending_recs} Trending Recommendations:")
        st.dataframe(trending_recs)

st.markdown("---")
st.info("Note: Deep Learning models were trained but are not integrated into this Streamlit app for simplicity and performance reasons. The personalized recommendations are generated using the Gradient Boosting Classifier.")
