import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import os

PLOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'plots')
sns.set_style('whitegrid')


def _save_plot(filename):
    os.makedirs(PLOT_DIR, exist_ok=True)
    path = os.path.join(PLOT_DIR, filename)
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return filename


def class_distribution(df):
    plt.figure(figsize=(6, 4))
    df['real_label'].value_counts().plot(kind='bar', color=['#e74c3c', '#2ecc71'])
    plt.title('Class Distribution (Fake vs Real)')
    plt.xlabel('Label')
    plt.ylabel('Count')
    plt.xticks(rotation=0)
    return _save_plot('class_distribution.png')


def word_frequency(df, column='text', top_n=20):
    from collections import Counter
    words = ' '.join(df[column].dropna()).split()
    common = Counter(words).most_common(top_n)
    words_list, counts = zip(*common)

    plt.figure(figsize=(10, 6))
    plt.barh(words_list[::-1], counts[::-1], color='#3498db')
    plt.title(f'Top-{top_n} Most Frequent Words')
    plt.xlabel('Frequency')
    return _save_plot('word_frequency.png')


def text_length_distribution(df, column='text'):
    df['text_length'] = df[column].dropna().apply(len)
    plt.figure(figsize=(8, 5))
    plt.hist(df['text_length'], bins=50, color='#9b59b6', alpha=0.7, edgecolor='black')
    plt.title('Text Length Distribution')
    plt.xlabel('Length (characters)')
    plt.ylabel('Frequency')
    return _save_plot('text_length_distribution.png')


def source_ranking(df, top_n=20):
    if 'source' not in df.columns:
        return None
    sources = df['source'].value_counts().head(top_n)
    plt.figure(figsize=(10, 6))
    sources.plot(kind='barh', color='#1abc9c')
    plt.title(f'Top-{top_n} News Sources')
    plt.xlabel('Number of Publications')
    return _save_plot('source_ranking.png')


def generate_all_plots(df):
    return {
        'class_distribution': class_distribution(df),
        'word_frequency': word_frequency(df),
        'text_length_distribution': text_length_distribution(df),
        'source_ranking': source_ranking(df),
    }
