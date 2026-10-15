# Reference papers

Three open-access papers supporting this project. All were downloaded from the
publishers' own sites and are free to redistribute under their licences.

---

## 1. The dataset we use

**A New Estimate of the Average Earth Surface Land Temperature Spanning 1753 to 2011**

Rohde, R., Muller, R. A., Jacobsen, R., Muller, E., Perlmutter, S., Rosenfeld, A.,
Wurtele, J., Groom, D., & Wickham, C. (2013).
*Geoinformatics & Geostatistics: An Overview*, 1(1).
https://doi.org/10.4172/2327-4581.1000101

File: `01_Rohde_2013_Berkeley_Earth_Land_Temperature_1753-2011.pdf` (7 pages)

**Why we cite it:** this is the paper behind the exact dataset we analyse. It
describes how Berkeley Earth built the 1753–2011 land temperature record, which
is the data we download from Kaggle. Use it to justify the choice of dataset and
to explain why every reading carries an uncertainty value.

---

## 2. Spark vs Hadoop on weather data

**Novel Approach for Spatiotemporal Weather Data Analysis**

Radhika, T. V., Gouda, K. C., & Sathish Kumar, S. (2022).
*International Journal of Advanced Computer Science and Applications (IJACSA)*, 13(7).
Licence: CC BY 4.0.

File: `02_Radhika_2022_Spatiotemporal_Weather_Data_Spark_vs_Hadoop.pdf` (7 pages)

**Why we cite it:** it compares Apache Spark against Hadoop MapReduce on weather
data and reports Spark as the more computationally efficient of the two at equal
configuration. This supports objective 8, our own benchmark of pandas vs Spark
vs MapReduce.

---

## 3. MapReduce on weather logs

**Decision Analysis of the Weather Log by Hadoop**

Wu, H. (2016). *Proceedings of the International Conference on Communication and
Electronic Information Engineering (CEIE 2016)*. Atlantis Press.
Licence: CC BY-NC 4.0.

File: `03_Wu_2016_Decision_Analysis_Weather_Log_Hadoop.pdf` (9 pages)

**Why we cite it:** it uses HDFS for storage and MapReduce for parallel analysis
of weather logs, then visualises temperature change — the same architecture as
our stages 1 to 3.
