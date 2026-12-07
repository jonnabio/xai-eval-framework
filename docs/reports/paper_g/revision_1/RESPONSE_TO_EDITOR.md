<!-- Internal: Paper G, revision 1, response to the editor's pre-review requests of 2026-12-07.
Built into build/paper_g_rev1_response.docx/.pdf by scripts/build_revision.py, which drops this
header and the change ids. In Spanish, as the editor wrote. -->

Estimado editor:

Agradezco las observaciones sobre el manuscrito *Do faithfulness metrics agree? Metric-dependent
rankings of post-hoc explanations on tabular data* (envío 8895). A continuación se responde a
cada una, con el problema identificado y la corrección realizada. Se adjunta el manuscrito
corregido y una versión con todos los cambios marcados en control de cambios. Ningún resultado,
cifra, figura, tabla ni conclusión del estudio cambió; el manuscrito mantiene 16 páginas.

**1. Rótulo «Equation» en las ecuaciones.**

*Problema.* Las cinco ecuaciones numeradas se identificaban solo con el número entre paréntesis,
(1) a (5), aunque el texto las cita como «Equation (n)».

*Corrección.* Cada ecuación lleva ahora el rótulo «Equation (1)» a «Equation (5)» en el margen
derecho, la misma forma con que el texto la cita. (C-001)

**2. Roles y contribuciones CRediT.**

*Problema.* El artículo tiene un solo autor, y la sección *Author contributions* aplazaba la
declaración CRediT hasta la aceptación.

*Corrección.* La sección declara ahora los roles CRediT del autor único: Conceptualization, Data
curation, Formal analysis, Investigation, Methodology, Project administration, Resources,
Software, Validation, Visualization, Writing – original draft y Writing – review & editing. Se
indica que Funding acquisition y Supervision no aplican. El nombre se omite en el archivo
anonimizado para preservar la revisión doble ciego, y se incluirá en la versión final. (C-002)

**3. Comprobación referencia por referencia según APA 7 y referencias sin DOI.**

*Problema.* Algunas referencias no tenían DOI, y la comprobación encontró otras desviaciones
de APA 7.

*Corrección.* Se revisaron una por una las 50 referencias, más la nueva del punto 4, contra APA 7
y contra el registro de su DOI o de su editor.
De las 51, 43 tienen DOI, y cada DOI resuelve y coincide con el registro. Las 8 restantes no
tienen DOI por las razones siguientes:

- Lundberg y Lee (2017), Yeh et al. (2019) y Hooker et al. (2019) se publicaron en *Advances in
  Neural Information Processing Systems* (NeurIPS), vols. 30 y 32. NeurIPS no asignó DOI a sus
  actas antes de 2022 (los DOI 10.52202 empiezan en el vol. 35), y la búsqueda en Crossref no
  devuelve ninguno. Se cita la página oficial de las actas, como prescribe APA 7 cuando no hay DOI.
- Krishna et al. (2024), en *Transactions on Machine Learning Research*, y Zheng et al. (2025),
  en ICLR 2025, se publican en OpenReview, que no asigna DOI. Se cita el registro de OpenReview
  del artículo aceptado.
- Para estas cinco obras existe un preprint en arXiv con DOI (10.48550/arXiv.1705.07874,
  .1901.09392, .1806.10758, .2202.01602 y .2410.02970). Ese preprint es una versión distinta de
  la publicada con revisión por pares, por lo que no se usa en lugar de la versión de registro.
- Las tres referencias «Author (2026a, b, c)» son estudios previos del propio autor, enmascarados
  para la revisión doble ciego según la forma de APA 7 («Author», «[Details omitted for masked
  review]»). La referencia completa, con DOI cuando exista, se restituirá en la versión final.

La comprobación corrigió además 18 referencias según APA 7:

- número de artículo en lugar de páginas en siete artículos (C-003);
- año del número o volumen impreso de la versión de registro en cinco obras publicadas antes en
  línea (C-004);
- título de la serie y volumen separados en tres actas de NeurIPS (C-005);
- editores del volumen en un capítulo de libro editado (C-006);
- la forma de APA 7 para las autocitas enmascaradas (C-007);
- un guion no estándar en un apellido (C-008).

**4. Artículo de la revista Informática y Sistemas.**

*Problema.* El manuscrito no citaba ningún artículo de la revista.

*Corrección.* Se cita en la Introducción: Jumbo Castillo, F. A., Novillo Vicuña, J. P., Pacheco
Ordoñez, C. Y., & Franco Avila, J. K. (2025). Impacto de los sesgos en software informático
basado en inteligencia artificial. *Informática y Sistemas, 9*(1), 41–51.
https://doi.org/10.33936/isrtic.v9i1.7406. Esta revisión sistemática documenta resultados
sesgados de sistemas de inteligencia artificial en la evaluación crediticia, la predicción de
reincidencia y la selección de personal, ligados en parte a algoritmos complejos difíciles de
entender. Dos de los conjuntos de datos del estudio pertenecen a esos dominios: German credit
(evaluación crediticia) y COMPAS (predicción de reincidencia). Se cita como una de las razones por las que se examinan las
explicaciones de estos modelos. (C-009)

Quedo atento a cualquier otra indicación.

Atentamente,

Jonathan Herrera-Vásquez
