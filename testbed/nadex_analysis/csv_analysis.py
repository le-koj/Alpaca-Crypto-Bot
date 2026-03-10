# import dependencies
import pandas as pd
import streamlit as st

csv_data = pd.read_csv(r'NadexTransactions-072722-072722.csv')
st.write(csv_data)

filter_data = pd.read_csv(r'NadexTransactions-072722-072722.csv', usecols=["Type", "Description", "Amount"])
st.write(filter_data)