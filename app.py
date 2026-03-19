import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import random

st.set_page_config(page_title="A/B Chart Testing", page_icon="📊", layout="wide")

# ── Session state ────────────────────────────────────────────────────────────
for key, val in {"phase": "start", "chart_type": None}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Sidebar: dataset & variable selection (100%) ─────────────────────────────
st.sidebar.title("⚙️ Settings")
st.sidebar.subheader("Dataset")
uploaded_file = st.sidebar.file_uploader("Upload your own CSV (optional)", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    st.sidebar.success("Custom dataset loaded!")
else:
    df = pd.read_csv("disasters.csv")
    st.sidebar.info("Default dataset: disasters.csv")

numeric_cols = df.select_dtypes(include="number").columns.tolist()
all_cols = df.columns.tolist()
cat_cols = [c for c in all_cols if c not in numeric_cols]

st.sidebar.subheader("Variables")
default_y = "Deaths" if "Deaths" in numeric_cols else numeric_cols[0]
default_x = "Year" if "Year" in all_cols else all_cols[0]
default_group = "Entity" if "Entity" in cat_cols else (cat_cols[0] if cat_cols else None)

y_col = st.sidebar.selectbox("Y-axis (numeric)", numeric_cols,
                              index=numeric_cols.index(default_y))
x_col = st.sidebar.selectbox("X-axis", all_cols,
                              index=all_cols.index(default_x))
group_options = ["None"] + cat_cols
default_group_idx = group_options.index(default_group) if default_group in group_options else 0
group_sel = st.sidebar.selectbox("Group by (colours)", group_options,
                                  index=default_group_idx)
group_col = None if group_sel == "None" else group_sel
top_n = st.sidebar.slider("Max groups shown", 3, 12, 6)

st.sidebar.subheader("Business Question")
default_q = (
    "Which types of natural disasters have caused the most deaths, "
    "and how has the trend evolved over time?"
)
business_q = st.sidebar.text_area("Edit question", value=default_q, height=110)

# ── Header & Business Question (50%) ─────────────────────────────────────────
st.title("📊 A/B Chart Testing Experiment")
st.markdown("*Which chart type best answers the business question?*")
st.markdown("---")

st.markdown("## 🔍 Business Question")
st.info(f"**{business_q}**")

# ── Nice Widget: Dataset Overview + Year Range Filter (70%) ──────────────────
st.markdown("## 📋 Dataset Overview")

# Key metrics row
total_rows = len(df)
total_val = int(df[y_col].sum())
worst_idx = df[y_col].idxmax()
worst_year = df.loc[worst_idx, x_col] if x_col in df.columns else "N/A"
worst_val = int(df.loc[worst_idx, y_col])
if group_col and group_col in df.columns:
    worst_group = df.loc[worst_idx, group_col]
    worst_label = f"{worst_group} ({worst_year})"
else:
    worst_label = str(worst_year)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total records", f"{total_rows:,}")
c2.metric(f"Total {y_col}", f"{total_val:,}")
c3.metric(f"Worst {x_col}", worst_label)
c4.metric(f"Peak {y_col}", f"{worst_val:,}")

# Interactive year-range slider (only when x-axis is numeric)
if pd.api.types.is_numeric_dtype(df[x_col]):
    x_min, x_max = int(df[x_col].min()), int(df[x_col].max())
    year_range = st.slider(
        f"Filter {x_col} range",
        min_value=x_min, max_value=x_max,
        value=(x_min, x_max),
        step=1,
    )
    df_filtered = df[(df[x_col] >= year_range[0]) & (df[x_col] <= year_range[1])].copy()
else:
    df_filtered = df.copy()

# Data preview expander
with st.expander("Preview data"):
    st.dataframe(df_filtered.head(50), use_container_width=True)

# ── Data preparation ──────────────────────────────────────────────────────────
if group_col and group_col in df_filtered.columns:
    top_groups = df_filtered.groupby(group_col)[y_col].sum().nlargest(top_n).index
    df_display = df_filtered[df_filtered[group_col].isin(top_groups)].copy()
else:
    df_display = df_filtered.copy()

# ── Chart builders ────────────────────────────────────────────────────────────
def make_line_chart(df, x_col, y_col, group_col):
    fig, ax = plt.subplots(figsize=(11, 5))
    kwargs = dict(data=df, x=x_col, y=y_col, ax=ax)
    if group_col:
        kwargs["hue"] = group_col
    sns.lineplot(**kwargs)
    ax.set_title(f"{y_col} over {x_col}", fontsize=14, fontweight="bold")
    ax.set_xlabel(x_col, fontsize=11)
    ax.set_ylabel(y_col, fontsize=11)
    if group_col:
        ax.legend(title=group_col, bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=9)
    plt.xticks(rotation=45)
    plt.tight_layout()
    return fig


def make_bar_chart(df, x_col, y_col, group_col):
    fig, ax = plt.subplots(figsize=(11, 5))
    if group_col:
        df_agg = (
            df.groupby(group_col)[y_col]
            .sum()
            .reset_index()
            .sort_values(y_col, ascending=False)
        )
        sns.barplot(data=df_agg, x=group_col, y=y_col, palette="viridis", ax=ax)
        ax.set_xlabel(group_col, fontsize=11)
    else:
        df_agg = df.groupby(x_col)[y_col].sum().reset_index()
        sns.barplot(data=df_agg, x=x_col, y=y_col, ax=ax)
        ax.set_xlabel(x_col, fontsize=11)
    ax.set_title(f"Total {y_col} by {group_col or x_col}", fontsize=14, fontweight="bold")
    ax.set_ylabel(f"Total {y_col}", fontsize=11)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    return fig


# ── A/B Test (50%) ────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("## 🎲 A/B Chart Test")

if st.session_state.phase == "start":
    st.markdown("Click the button to see a randomly selected chart (Line or Bar).")
    if st.button("Show me a chart!", type="primary"):
        st.session_state.chart_type = random.choice(["A", "B"])
        st.session_state.phase = "chart"
        st.rerun()

elif st.session_state.phase == "chart":
    chart_type = st.session_state.chart_type
    chart_label = "Line Chart" if chart_type == "A" else "Bar Chart"

    st.markdown(f"### Chart {chart_type}: {chart_label}")

    if chart_type == "A":
        fig = make_line_chart(df_display, x_col, y_col, group_col)
    else:
        fig = make_bar_chart(df_display, x_col, y_col, group_col)

    st.pyplot(fig)
    plt.close(fig)

    st.markdown("")
    if st.button("🔄 Try another chart"):
        st.session_state.chart_type = random.choice(["A", "B"])
        st.rerun()
