from collections import defaultdict
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

def plot_pie_chart(data: pd.DataFrame, category_col, value_col, output_path="static/piechart.png"):
    data.groupby(category_col)[value_col].sum().plot.pie(autopct='%1.1f%%')
    plt.ylabel("") 
    plt.savefig(output_path)
    plt.close()
    return output_path

def plot_bar_chart(data: pd.DataFrame, category_col, value_col, output_path="static/barchart.png"):
    data.groupby(category_col)[value_col].sum().plot.bar()
    plt.ylabel(value_col)
    plt.xlabel(category_col)
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()
    return output_path
