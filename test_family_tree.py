import streamlit as st

from family_tree_builder import (
    get_family_tree_data,
    calculate_generations
)

from tree_view import render_tree_view


st.set_page_config(
    page_title="FamilyConnect | Tree Preview",
    page_icon="🌳",
    layout="wide"
)

st.title("🌳 FamilyConnect — New Family Tree")

family_id = 1

try:
    tree_data = get_family_tree_data(family_id)
    generation_data = calculate_generations(tree_data)

    render_tree_view(tree_data, generation_data)

except Exception as error:
    st.error(f"Unable to display family tree: {error}")