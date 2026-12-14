# Connect Streamlit to pagila
import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy import text
import pandas as pd

#Connecting to Pagila
@st.cache_resource
def get_engine():
    return create_engine(st.secrets["postgres"]["url"], connect_args={"options": f"-csearch_path=bookings"})


def run_query(query, params=None):
    engine = get_engine()

    with engine.connect() as connection:
        return pd.read_sql(
            text(query),
            connection,
            params=params)

