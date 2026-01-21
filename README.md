# Bank Statement Extractor💵

This is a simple utility to extract structured data from consolidated bank statements (e-statements) from popular banks in the Indonesia. Currently, this project supports extracting structured data from these banks:

1. Bank Central Asia (BCA)
2. Bank Mandiri (BMRI)
3. Bank Jago

This project automate the extraction of the e-statements records and optionally extracts other relevant metadata. It also saves the parsed data into an Excel file by default.

## Quickstart

I recommend using `uv` to install the dependencies. Clone the repo and then `uv sync` to install project dependencies.

To perform extraction, simply run:

```bash
$ python main.py data/jago_2025_12.pdf
Using 'jago' backend for extraction

----- METADATA ----------------------------
{'balance_personal': XXXXXXXXX.83,
 'balance_shared': 0.0,
 'current_shared': XXXXXXXXX.83,
 'period': 'Desember 2025'}

----- DATA --------------------------------
   page     pocket_id         date   time                                  description      amount      balance
0     2  1064XXXXXXXX  01 Des 2025  08.58  Bibit Autodebit XXXXX Pembayaran deng...      -XXXXXX.0   XXXXXXX.00
1     2  1064XXXXXXXX  01 Des 2025  09.20  Bibit XXXXXX Pembayaran dengan Jago Pa...    -XXXXXXX.0   XXXXXXX.00
2     2  1064XXXXXXXX  04 Des 2025  14.35  GoPay XXXXX- 1 Pembayar...                     -XXXXX.0   XXXXXXX.00
3     2  1064XXXXXXXX  07 Des 2025  06.17  FAHMI NOOR FIQRI Mandiri XXXXXXX Transfe...  XXXXXXXX.0   XXXXXXX.52
4     2  1064XXXXXXXX  07 Des 2025  06.17  FAHMI NOOR FIQRI Mandiri XXXXXXX Tran...      -XXXXXX.0   XXXXXXX.00
```

If the PDF is password protected (e.g. Bank Mandiri) you can specify it using the `-p` switch.

```bash
$ python main.py data/mandiri_2022_07.pdf -p
Password: 
Using 'mandiri' backend for extraction

----- METADATA ----------------------------
{'credit_amount': XXXXXXXX.0,
 'current_balance': XXXXXXXX.82,
 'debit_amount': XXXXXXXX.0,
 'previous_balance': XXXXXXXX.82}

----- DATA --------------------------------
   page transaction_date valuta_date                            description      amount flag     balance
0     3            01/07                                         Saldo Awal                   XXXXXXX.82
1     3            05/07       05/07  -UBP60148870801800000XXXXXXXXXXXXXXXX    XXXXX.00    D  XXXXXXX.82
2     3            06/07       06/07  -72101055 /0000332353/VAP-INDOMARET F   XXXXXX.00    D  XXXXXXX.82
3     3            07/07       07/07        -20220707BMRIIDJA01XXXXXXXXXXXX   XXXXXX.00    D  XXXXXXX.82
4     3            07/07       07/07        -20220707BMRIIDJA01XXXXXXXXXXXX     XXXX.00    D  XXXXXXX.82

```

The script will perform automatic detection of what backend extractor to use (bca, mandiri, jago) or you can specify it manually using the `-b` argument. You can also specify different output Excel path using the `-o` argument.

The extractor backend is based on PyPDF and it is super portable. You can simply copy the relevant backend to your project and use it. I might package this project in the future, if there is a demand for it.

## License

This project is licensed under the Apache 2.0 license.
