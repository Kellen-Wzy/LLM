import numpy as np
import pandas as pd


def analyze(df: pd.DataFrame) -> dict:
    """
    对 DataFrame 进行通用数据分析（不限定业务领域）
    根据列的数据类型自动选择分析方式
    """
    result = {}

    # 自动识别列类型
    col_types = _classify_columns(df)
    result["column_types"] = col_types

    # 1. 数据概览
    result["overview"] = _overview(df, col_types)

    # 2. 基础统计（数值列）
    result["basic_stats"] = _basic_stats(df, col_types)

    # 3. 分类列统计
    result["categorical_stats"] = _categorical_stats(df, col_types)

    # 4. 时间列分析
    result["time_stats"] = _time_stats(df, col_types)

    # 5. 分组聚合分析（分类+数值 交叉分析）
    result["group_analysis"] = _group_analysis(df, col_types)

    # 6. 相关性分析
    result["correlation"] = _correlation_analysis(df, col_types)

    # 7. 异常值检测
    result["outliers"] = _outlier_detection(df, col_types)

    # 8. 占比类指标（百分比列）
    result["percentage_stats"] = _percentage_stats(df, col_types)

    return result


def _classify_columns(df: pd.DataFrame) -> dict:
    """
    自动识别每列的数据类型
    返回 {列名: {"type": "numeric|categorical|datetime|percentage|text", ...}}
    """
    col_types = {}
    for col in df.columns:
        dtype = df[col].dtype
        nunique = df[col].nunique()
        info = {"dtype": str(dtype), "nunique": int(nunique)}

        # 尝试解析为日期
        if dtype == "object":
            try:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
                if parsed.notna().sum() > len(df) * 0.5:
                    info["type"] = "datetime"
                    col_types[col] = info
                    continue
            except Exception:
                pass

        if np.issubdtype(dtype, np.number):
            # 判断是否为百分比列（值在 0-1 之间且列名含相关关键词）
            series = df[col].dropna()
            pct_keywords = ["率", "比", "占比", "ratio", "rate", "percent", "%"]
            is_pct = (series.min() >= 0 and series.max() <= 1.5 and
                      any(kw in col.lower() for kw in pct_keywords))
            info["type"] = "percentage" if is_pct else "numeric"
            if is_pct:
                info["min"] = round(float(series.min()), 4)
                info["max"] = round(float(series.max()), 4)
        elif np.issubdtype(dtype, np.datetime64):
            info["type"] = "datetime"
        elif dtype == "object" or dtype.name == "category":
            if nunique <= min(20, len(df) * 0.5):
                info["type"] = "categorical"
            else:
                info["type"] = "text"
        else:
            info["type"] = "text"

        col_types[col] = info
    return col_types


def _overview(df: pd.DataFrame, col_types: dict) -> dict:
    """数据概览"""
    missing = df.isnull().sum()
    missing_pct = (missing / len(df) * 100).round(2)

    type_summary = {}
    for col, info in col_types.items():
        t = info["type"]
        type_summary.setdefault(t, []).append(col)

    return {
        "rows": len(df),
        "cols": len(df.columns),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing": {col: int(val) for col, val in missing.items()},
        "missing_pct": {col: float(val) for col, val in missing_pct.items()},
        "total_missing_pct": round(df.isnull().sum().sum() / (df.shape[0] * df.shape[1]) * 100, 2),
        "type_summary": type_summary,
    }


def _basic_stats(df: pd.DataFrame, col_types: dict) -> dict:
    """数值列基础统计"""
    numeric_cols = [c for c, info in col_types.items() if info["type"] in ("numeric", "percentage")]
    if not numeric_cols:
        return {"message": "无数值列"}

    stats = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        stats[col] = {
            "count": int(series.count()),
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "std": round(float(series.std()), 2),
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
            "q25": round(float(series.quantile(0.25)), 2),
            "q75": round(float(series.quantile(0.75)), 2),
        }
    return stats


def _categorical_stats(df: pd.DataFrame, col_types: dict) -> dict:
    """分类列统计"""
    cat_cols = [c for c, info in col_types.items() if info["type"] == "categorical"]
    if not cat_cols:
        return {"message": "无分类列"}

    stats = {}
    for col in cat_cols:
        vc = df[col].value_counts()
        stats[col] = {
            "unique_count": int(df[col].nunique()),
            "top_values": {str(k): int(v) for k, v in vc.head(10).items()},
            "distribution_pct": {str(k): round(v / len(df) * 100, 1) for k, v in vc.head(10).items()},
        }
    return stats


def _time_stats(df: pd.DataFrame, col_types: dict) -> dict:
    """时间列分析"""
    time_cols = [c for c, info in col_types.items() if info["type"] == "datetime"]
    if not time_cols:
        return {"message": "无时间列"}

    stats = {}
    for col in time_cols:
        series = pd.to_datetime(df[col], errors="coerce").dropna()
        if len(series) == 0:
            continue
        stats[col] = {
            "min": str(series.min()),
            "max": str(series.max()),
            "span_days": (series.max() - series.min()).days,
            "count": int(len(series)),
        }
        # 按月/日分组计数
        if series.dt.month.nunique() > 1:
            month_dist = series.dt.to_period("M").value_counts().sort_index()
            stats[col]["monthly_distribution"] = {str(k): int(v) for k, v in month_dist.items()}
        elif series.dt.day.nunique() > 1:
            day_dist = series.dt.date.value_counts().sort_index()
            stats[col]["daily_distribution"] = {str(k): int(v) for k, v in day_dist.items()}
    return stats


def _group_analysis(df: pd.DataFrame, col_types: dict) -> dict:
    """分组聚合分析：分类列 x 数值列"""
    cat_cols = [c for c, info in col_types.items() if info["type"] == "categorical"]
    num_cols = [c for c, info in col_types.items() if info["type"] in ("numeric", "percentage")]

    if not cat_cols or not num_cols:
        return {"message": "需要至少一个分类列和一个数值列"}

    results = {}
    for cat_col in cat_cols[:3]:  # 最多3个分类维度
        nunique = df[cat_col].nunique()
        if nunique > 15 or nunique < 2:
            continue

        group = df.groupby(cat_col)[num_cols].agg(["mean", "sum", "count"])
        group_data = {}
        for num_col in num_cols:
            col_data = {}
            for cat_val in df[cat_col].unique():
                mask = df[cat_col] == cat_val
                subset = df.loc[mask, num_col].dropna()
                if len(subset) > 0:
                    col_data[str(cat_val)] = {
                        "mean": round(float(subset.mean()), 2),
                        "sum": round(float(subset.sum()), 2),
                        "count": int(len(subset)),
                    }
            if col_data:
                group_data[num_col] = col_data
        if group_data:
            results[cat_col] = group_data
    return results


def _correlation_analysis(df: pd.DataFrame, col_types: dict) -> dict:
    """相关性分析"""
    numeric_cols = [c for c, info in col_types.items() if info["type"] in ("numeric", "percentage")]
    if len(numeric_cols) < 2:
        return {"message": "数值列不足2个"}

    corr_matrix = df[numeric_cols].corr().round(3)
    strong_corr = []
    for i in range(len(numeric_cols)):
        for j in range(i + 1, len(numeric_cols)):
            val = corr_matrix.iloc[i, j]
            if abs(val) > 0.5:
                strong_corr.append({
                    "col1": numeric_cols[i],
                    "col2": numeric_cols[j],
                    "correlation": round(float(val), 3),
                    "strength": "强正相关" if val > 0.7 else ("正相关" if val > 0 else "强负相关" if val < -0.7 else "负相关"),
                })

    return {
        "matrix": corr_matrix.to_dict(),
        "strong_correlations": strong_corr,
    }


def _outlier_detection(df: pd.DataFrame, col_types: dict) -> dict:
    """异常值检测"""
    numeric_cols = [c for c, info in col_types.items() if info["type"] in ("numeric",)]
    if not numeric_cols:
        return {"message": "无数值列"}

    outliers = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outlier_count = int(((series < lower) | (series > upper)).sum())
        if outlier_count > 0:
            outliers[col] = {
                "count": outlier_count,
                "percentage": round(outlier_count / len(series) * 100, 2),
                "lower_bound": round(float(lower), 2),
                "upper_bound": round(float(upper), 2),
            }
    return outliers if outliers else {"message": "未检测到明显异常值"}


def _percentage_stats(df: pd.DataFrame, col_types: dict) -> dict:
    """百分比类列统计"""
    pct_cols = [c for c, info in col_types.items() if info["type"] == "percentage"]
    if not pct_cols:
        return {"message": "无百分比列"}

    stats = {}
    for col in pct_cols:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        stats[col] = {
            "mean": round(float(series.mean()) * 100, 2),
            "median": round(float(series.median()) * 100, 2),
            "min": round(float(series.min()) * 100, 2),
            "max": round(float(series.max()) * 100, 2),
        }
    return stats
