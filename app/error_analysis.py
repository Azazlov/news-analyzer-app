import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import os

PLOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'plots')
sns.set_style('whitegrid')


def plot_confusion_matrix(cm, labels, filename='confusion_matrix.png'):
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=labels, yticklabels=labels)
    plt.title('Confusion Matrix')
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    os.makedirs(PLOT_DIR, exist_ok=True)
    path = os.path.join(PLOT_DIR, filename)
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return filename


def analyze_errors(df, text_column='text', title_column='title'):
    fake_as_real = df[(df['real_label'] == 'fake') & (df['predicted_label'] == 'real')]
    real_as_fake = df[(df['real_label'] == 'real') & (df['predicted_label'] == 'fake')]

    cols = [text_column]
    if title_column in df.columns:
        cols.insert(0, title_column)

    results = {
        'fake_as_real_count': len(fake_as_real),
        'real_as_fake_count': len(real_as_fake),
        'fake_as_real_samples': fake_as_real.head(10)[cols].to_dict('records'),
        'real_as_fake_samples': real_as_fake.head(10)[cols].to_dict('records'),
    }

    fake_as_real['text_len'] = fake_as_real[text_column].apply(len)
    real_as_fake['text_len'] = real_as_fake[text_column].apply(len)

    results['avg_length_fake_as_real'] = float(fake_as_real['text_len'].mean()) if len(fake_as_real) > 0 else 0
    results['avg_length_real_as_fake'] = float(real_as_fake['text_len'].mean()) if len(real_as_fake) > 0 else 0

    return results
