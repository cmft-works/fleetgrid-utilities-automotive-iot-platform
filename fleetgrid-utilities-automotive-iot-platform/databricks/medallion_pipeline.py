# Databricks pattern: landing -> bronze Delta -> silver validated Delta -> gold marts
from pyspark.sql import functions as F
