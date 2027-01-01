from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="European Bank Churn", layout="wide")

@st.cache_data
def load():
    d = pd.read_csv(Path(__file__).parent / "churn.csv")
    d["AgeGroup"] = pd.cut(d.Age, [0, 29, 45, 60, 200], labels=["<30", "30-45", "46-60", "60+"]).astype(str)
    d["CreditBand"] = pd.cut(d.CreditScore, [0, 579, 699, 900], labels=["Low", "Medium", "High"]).astype(str)
    d["TenureGroup"] = pd.cut(d.Tenure, [-1, 2, 6, 99], labels=["New", "Mid-term", "Long-term"]).astype(str)
    cut = d.loc[d.Balance > 0, "Balance"].median()
    d["BalanceSegment"] = "Low"
    d.loc[d.Balance >= cut, "BalanceSegment"] = "High"
    d.loc[d.Balance == 0, "BalanceSegment"] = "Zero"
    return d, cut

data, cut = load()
d = data
st.sidebar.header("Segment filters")
for col in ["Geography", "Gender", "AgeGroup", "CreditBand", "TenureGroup", "BalanceSegment"]:
    options = sorted(data[col].unique())
    d = d[d[col].isin(st.sidebar.multiselect(col, options, options))]

st.title("Customer Churn: European Banking")
if d.empty:
    st.warning("No customers match these filters.")
    st.stop()

def rate(x):
    return f"{x.Exited.mean():.1%}" if len(x) else "n/a"

def bars(col, frame):
    g = frame.groupby(col, as_index=False).agg(ChurnRate=("Exited", "mean"), Customers=("Exited", "size"), Churned=("Exited", "sum"))
    fig = px.bar(g, x=col, y="ChurnRate", hover_data=["Customers", "Churned"], text_auto=".1%")
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig, width="stretch")

active, idle = d[d.IsActiveMember == 1].Exited.mean(), d[d.IsActiveMember == 0].Exited.mean()
k = st.columns(5)
k[0].metric("Customers", f"{len(d):,}")
k[1].metric("Churn rate", rate(d))
k[2].metric("High-value churn", rate(d[d.BalanceSegment == "High"]))
k[3].metric("Risk index (vs all)", f"{d.Exited.mean() / data.Exited.mean():.2f}")
k[4].metric("Inactive / active churn", f"{idle / active:.2f}x" if active > 0 and pd.notna(idle) else "n/a")

t1, t2, t3, t4 = st.tabs(["Summary", "Geography", "Age & tenure", "High-value explorer"])
with t1:
    dim = st.selectbox("Drill down by", ["Gender", "NumOfProducts", "IsActiveMember", "CreditBand", "BalanceSegment"])
    bars(dim, d)
    value = st.selectbox("View customers in", sorted(d[dim].unique()))
    st.dataframe(d[d[dim] == value], hide_index=True)
with t2:
    bars("Geography", d)
    st.subheader("Churn rate: geography by age")
    st.dataframe(d.pivot_table(index="Geography", columns="AgeGroup", values="Exited").style.format("{:.1%}", na_rep="-"))
with t3:
    left, right = st.columns(2)
    with left:
        bars("AgeGroup", d)
    with right:
        bars("TenureGroup", d)
with t4:
    floor = st.slider("Minimum balance", 0, int(data.Balance.max()), int(cut), 5000)
    h = d[d.Balance >= floor]
    lost = h[h.Exited == 1]
    a, b, c = st.columns(3)
    a.metric("Churn rate", rate(h))
    b.metric("Churned customers", f"{len(lost):,}")
    c.metric("Balance lost", f"{lost.Balance.sum() / 1e6:,.1f}M")
    if len(h):
        st.plotly_chart(px.scatter(h, x="EstimatedSalary", y="Balance", color=h.Exited.map({0: "Retained", 1: "Churned"}), opacity=0.5), width="stretch")
    st.dataframe(lost.sort_values("Balance", ascending=False), hide_index=True)
