FROM python:3.11-slim

ENV QC_TEMPLATE_DIR=/opt/templates \
    TEMPLATEFLOW_HOME=/tmp/templateflow \
    MPLCONFIGDIR=/tmp/matplotlib \
    NILEARN_DATA=/tmp/nilearn_data

COPY . /src
RUN pip install --no-cache-dir "/src[test]" templateflow \
 && python /src/scripts/fetch_templates.py \
 && rm -rf /tmp/templateflow /tmp/nilearn_data \
 && pip uninstall -y templateflow

WORKDIR /src
CMD ["qc-render"]
