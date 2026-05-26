import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "SimSun", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False


def generate(df: pd.DataFrame, analysis_result: dict, output_dir: str) -> list[str]:
    """
    根据数据类型自动生成合适的图表
    """
    os.makedirs(output_dir, exist_ok=True)
    chart_files = []
    chart_idx = 1

    col_types = analysis_result.get("column_types", {})
    cat_cols = [c for c, info in col_types.items() if info["type"] == "categorical"]
    num_cols = [c for c, info in col_types.items() if info["type"] == "numeric"]
    pct_cols = [c for c, info in col_types.items() if info["type"] == "percentage"]
    time_cols = [c for c, info in col_types.items() if info["type"] == "datetime"]

    # 1. 分类列分布图（柱状图或饼图）
    for col in cat_cols[:3]:
        vc = df[col].value_counts()
        if len(vc) <= 8:
            path = _pie_chart(vc.to_dict(), f"{col} 分布", output_dir, chart_idx)
        else:
            path = _bar_chart(vc.head(10).to_dict(), f"{col} TOP10 分布", col, "数量", output_dir, chart_idx)
        if path:
            chart_files.append(path)
            chart_idx += 1

    # 2. 数值列分布图（直方图）
    for col in num_cols[:4]:
        series = df[col].dropna()
        if len(series) > 5:
            path = _histogram(series, f"{col} 分布", col, output_dir, chart_idx)
            if path:
                chart_files.append(path)
                chart_idx += 1

    # 3. 分类+数值 柱状图（各分类的数值均值/总和对比）
    for cat_col in cat_cols[:2]:
        for num_col in num_cols[:2]:
            grouped = df.groupby(cat_col)[num_col].mean().sort_values(ascending=False)
            if len(grouped) > 1:
                path = _bar_chart(
                    {str(k): round(float(v), 2) for k, v in grouped.items()},
                    f"各{cat_col}的{num_col}对比", cat_col, f"平均{num_col}",
                    output_dir, chart_idx
                )
                if path:
                    chart_files.append(path)
                    chart_idx += 1

    # 4. 时间趋势图（折线图）
    for tcol in time_cols[:1]:
        for num_col in num_cols[:3]:
            ts = df[[tcol, num_col]].dropna()
            if len(ts) < 2:
                continue
            ts[tcol] = pd.to_datetime(ts[tcol], errors="coerce")
            ts = ts.dropna().sort_values(tcol)
            # 按日期聚合
            agg = ts.groupby(ts[tcol].dt.to_period("M"))[num_col].mean()
            if len(agg) > 1:
                path = _line_chart(
                    {str(k): round(float(v), 2) for k, v in agg.items()},
                    f"{num_col} 趋势", "时间", num_col, output_dir, chart_idx
                )
                if path:
                    chart_files.append(path)
                    chart_idx += 1

    # 5. 百分比指标对比（柱状图）
    if pct_cols:
        pct_means = {}
        for col in pct_cols:
            mean_val = df[col].dropna().mean()
            if not np.isnan(mean_val):
                pct_means[col] = round(float(mean_val) * 100, 1)
        if pct_means:
            path = _bar_chart(pct_means, "百分比指标对比", "指标", "百分比(%)", output_dir, chart_idx)
            if path:
                chart_files.append(path)
                chart_idx += 1

    # 6. 相关性热力图
    if len(num_cols) >= 2 and len(num_cols) <= 15:
        corr_df = df[num_cols].corr()
        path = _heatmap(corr_df, "变量相关性热力图", output_dir, chart_idx)
        if path:
            chart_files.append(path)
            chart_idx += 1

    # 7. 分类维度的堆叠/分组柱状图（如果有多个数值列）
    for cat_col in cat_cols[:1]:
        if len(num_cols) >= 2 and df[cat_col].nunique() <= 8:
            grouped = df.groupby(cat_col)[num_cols[:4]].mean()
            path = _grouped_bar_chart(grouped, f"各{cat_col}多指标对比", cat_col, output_dir, chart_idx)
            if path:
                chart_files.append(path)
                chart_idx += 1

    return chart_files


def _pie_chart(data: dict, title: str, output_dir: str, idx: int) -> str | None:
    if not data:
        return None
    labels = list(data.keys())
    values = list(data.values())
    fig, ax = plt.subplots(figsize=(8, 6))
    colors = plt.cm.Set3(np.linspace(0, 1, len(labels)))
    ax.pie(values, labels=labels, autopct="%1.1f%%", colors=colors, startangle=90)
    ax.set_title(title, fontsize=14, fontweight="bold")
    plt.tight_layout()
    path = os.path.join(output_dir, f"chart_{idx}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _bar_chart(data: dict, title: str, xlabel: str, ylabel: str, output_dir: str, idx: int) -> str | None:
    if not data:
        return None
    labels = [str(k) for k in data.keys()]
    values = list(data.values())
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(range(len(labels)), values, color=plt.cm.Set2(np.linspace(0, 1, len(labels))))
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=14, fontweight="bold")
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{val:.1f}" if isinstance(val, float) else str(val),
                ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    path = os.path.join(output_dir, f"chart_{idx}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _line_chart(data: dict, title: str, xlabel: str, ylabel: str, output_dir: str, idx: int) -> str | None:
    if not data or len(data) < 2:
        return None
    labels = list(data.keys())
    values = list(data.values())
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(range(len(labels)), values, "o-", color="#409eff", linewidth=2, markersize=8)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.grid(True, alpha=0.3)
    for i, v in enumerate(values):
        ax.annotate(f"{v:.1f}" if isinstance(v, float) else str(v),
                    (i, v), textcoords="offset points", xytext=(0, 10), ha="center", fontsize=9)
    plt.tight_layout()
    path = os.path.join(output_dir, f"chart_{idx}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _histogram(series: pd.Series, title: str, xlabel: str, output_dir: str, idx: int) -> str | None:
    if len(series) < 5:
        return None
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.hist(series, bins=min(30, max(5, len(series) // 3)), color="steelblue", edgecolor="white", alpha=0.8)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("频次")
    ax.set_title(title, fontsize=14, fontweight="bold")
    plt.tight_layout()
    path = os.path.join(output_dir, f"chart_{idx}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _heatmap(corr_matrix: pd.DataFrame, title: str, output_dir: str, idx: int) -> str | None:
    if corr_matrix.empty:
        return None
    size = max(8, len(corr_matrix))
    fig, ax = plt.subplots(figsize=(size, max(6, size * 0.8)))
    im = ax.imshow(corr_matrix.values, cmap="RdYlBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_matrix.columns)))
    ax.set_yticks(range(len(corr_matrix.columns)))
    ax.set_xticklabels(corr_matrix.columns, rotation=45, ha="right", fontsize=9)
    ax.set_yticklabels(corr_matrix.columns, fontsize=9)
    for i in range(len(corr_matrix)):
        for j in range(len(corr_matrix)):
            val = corr_matrix.iloc[i, j]
            color = "white" if abs(val) > 0.5 else "black"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=color, fontsize=8)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title(title, fontsize=14, fontweight="bold")
    plt.tight_layout()
    path = os.path.join(output_dir, f"chart_{idx}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _grouped_bar_chart(grouped: pd.DataFrame, title: str, xlabel: str, output_dir: str, idx: int) -> str | None:
    """多指标分组柱状图"""
    if grouped.empty or len(grouped) < 2:
        return None
    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(grouped.index))
    width = 0.8 / len(grouped.columns)
    colors = plt.cm.Set2(np.linspace(0, 1, len(grouped.columns)))
    for i, col in enumerate(grouped.columns):
        vals = grouped[col].values
        ax.bar(x + i * width, vals, width, label=col, color=colors[i])
    ax.set_xticks(x + width * (len(grouped.columns) - 1) / 2)
    ax.set_xticklabels(grouped.index, rotation=45, ha="right")
    ax.set_xlabel(xlabel)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.legend(fontsize=9)
    plt.tight_layout()
    path = os.path.join(output_dir, f"chart_{idx}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path
