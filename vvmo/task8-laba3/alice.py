import re
from pathlib import Path

import numpy as np
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import (
    ENGLISH_STOP_WORDS,
    CountVectorizer,
    TfidfTransformer,
)


def split_chapters(text):
    book = text.split("*** END OF THE PROJECT GUTENBERG EBOOK", 1)[0]
    parts = re.split(r"^CHAPTER ([IVX]+)\.[ \t]*\n([^\n]+)\n", book, flags=re.M)
    chapters = []
    for i in range(1, len(parts), 3):
        chapters.append((parts[i], parts[i + 1].strip(), parts[i + 2]))
    if len(chapters) != 12:
        raise ValueError(f"ожидалось 12 глав, найдено {len(chapters)}")
    return chapters


def clean(text):
    text = text.lower().replace("’", "'")
    text = re.sub(r"\[illustration[^\]]*\]", " ", text)
    text = re.sub(r"(?:can't|won't|shan't)\b", " not ", text)
    text = re.sub(r"n't\b", " not", text)
    text = re.sub(r"'(?:s|d|ll|re|ve|m)\b", "", text)
    words = re.findall(r"[a-z]{2,}", text)
    return " ".join(word for word in words if word not in ENGLISH_STOP_WORDS)


def top_indices(weights, count):
    return np.argsort(-weights, kind="stable")[:count]


def main():
    folder = Path(__file__).resolve().parent
    text = (folder / "11-0.txt").read_text(encoding="utf-8-sig")
    chapters = split_chapters(text)
    documents = [clean(body) for _, _, body in chapters]

    vectorizer = CountVectorizer()
    counts = vectorizer.fit_transform(documents)
    words = vectorizer.get_feature_names_out()
    tfidf = TfidfTransformer().fit_transform(counts).toarray()

    lda = LatentDirichletAllocation(n_components=4, max_iter=100, random_state=42)
    chapter_topics = lda.fit_transform(counts)
    topic_words = [words[top_indices(row, 20)] for row in lda.components_]

    lines = ["# Результаты обработки текста", "",
             f"В {len(chapters)} главах после очистки осталось {counts.sum()} токенов. "
             f"В словаре {len(words)} словоформ.", "",
             "## Темы LDA", ""]
    for number, terms in enumerate(topic_words, 1):
        lines.append(f"- Тема {number}: {', '.join(terms)}.")

    lines += ["", "## Сравнение по главам", "",
              "Последний столбец показывает число общих слов между топ-20 TF-IDF "
              "главы и топ-20 её доминирующей темы.", "",
              "| Глава | Тема 1 | Тема 2 | Тема 3 | Тема 4 | Доминирующая тема | Общих слов |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    tfidf_lines = []
    for i, (number, title, _) in enumerate(chapters):
        indices = top_indices(tfidf[i], 20)
        dominant = np.argmax(chapter_topics[i])
        common = set(words[indices]) & set(topic_words[dominant])
        shares = " | ".join(f"{share:.2%}" for share in chapter_topics[i])
        lines.append(f"| {number} | {shares} | {dominant + 1} | {len(common)} |")

        tfidf_lines += [f"### {number} — {title}", ""]
        for rank, index in enumerate(indices, 1):
            tfidf_lines.append(f"{rank}. `{words[index]}` — {tfidf[i, index]:.6f}")
        tfidf_lines.append("")

    lines += ["", "## Топ-20 TF-IDF по главам", ""] + tfidf_lines
    (folder / "results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"обработано глав: {len(chapters)}, результаты в results.md")


if __name__ == "__main__":
    main()
