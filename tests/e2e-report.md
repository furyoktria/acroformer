# E2E report

- When: 2026-11-28 12:47:29 WIB
- PyMuPDF: 1.26.5
- Result: PASS (39/39 checks)
- Page as a viewer draws it: [e2e-filled-page1.png](e2e-filled-page1.png)

| check | result | detail |
|---|---|---|
| flat form + values: exit code 0 | pass |  |
| default output name is <input>_filled.pdf | pass |  |
| the flat source file is not changed | pass |  |
| all 20 fields of the sample form are present | pass | 20 |
| read back p01_nama_lengkap | pass | "Siti Nur'aini Wulandari" |
| read back p01_tempat_tanggal_lahir_dd | pass | '07' |
| read back p01_tempat_tanggal_lahir_mm | pass | '11' |
| read back p01_tempat_tanggal_lahir_yyyy | pass | '1991' |
| read back p01_kode_pos | pass | '12730' |
| read back p01_pekerjaan | pass | 'Apoteker' |
| read back p01_alamat | pass | 'Jl. Kebon Jeruk Raya No. 27, RT 004/RW 011' |
| read back p01_alamat_2 | pass | 'Jakarta Barat' |
| read back p01_reguler | pass | 'Yes' |
| read back p01_keluarga | pass | 'Off' |
| read back p01_lainnya | pass | 'Yes' |
| read back p01_lainnya_2 | pass | 'Yayasan' |
| fields with no value stay empty | pass | {} |
| p01_nama_lengkap is drawn on the page | pass | dark pixels 912 -> 1363 |
| p01_kode_pos is drawn on the page | pass | dark pixels 250 -> 381 |
| p01_reguler is drawn on the page | pass | dark pixels 94 -> 139 |
| a checkbox set to false stays blank on the page | pass | dark pixels 78 -> 78 |
| pypdf reads the same text value | pass | Siti Nur'aini Wulandari |
| pypdf reads the checked box as on | pass | /Yes |
| fillable input, output on top of the input: exit code 0 | pass |  |
| the box is now off | pass | Off |
| the text is replaced | pass | Dosen |
| values from the first run are kept | pass |  |
| no temporary file is left | pass |  |
| bad values: exit code 2 | pass | 2 |
| bad values: no output file | pass |  |
| typo gets a suggestion | pass | error: p01_nama_lengkp: no such field (did you mean p01_nama_lengkap?) |
| too-long comb value is reported | pass |  |
| string in a checkbox is reported | pass |  |
| boolean in a text field is reported | pass |  |
| all 4 problems are in one run | pass | ['4 problem(s). No file was written.'] |
| bad values on a fillable input leave that file as it was | pass |  |
| values file that is not an object: exit code 2, no file | pass | expected a JSON object {field name: value} |
| values file with broken JSON: exit code 2, no traceback | pass | cannot read values: Expecting property name enclosed in double quotes: line 1 co |
| without --fill: writes <input>_acroform.pdf with 20 empty fields | pass |  |
