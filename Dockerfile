# Everything needed to turn data/ and the LaTeX sources into the PDF
FROM debian:13-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      latexmk make python3-matplotlib python3-numpy fonts-dejavu-core \
      texlive-latex-extra texlive-pictures texlive-science texlive-fonts-recommended lmodern cm-super \
    && rm -rf /var/lib/apt/lists/*
ENV HOME=/tmp MPLCONFIGDIR=/tmp/mpl SOURCE_DATE_EPOCH=1797379200
WORKDIR /work
CMD ["make", "inside"]
