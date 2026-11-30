# Fork Bric di OCA/payroll (ramo 18.0-hr-version)

Ramo `18.0` di OCA/payroll con il contratto su `hr.version` (backport di Odoo 19 fornito da
`Bric91/bric_hr_contract_version` >= 18.0.4.0.0) al posto di `hr_contract`, che non va installato.

- `payroll` e `payroll_account` dipendono da `hr_holidays` + `bric_hr_contract_version` (non più
  `hr_work_entry_holidays`): cedolini, righe, input e giorni lavorati hanno `contract_id` su `hr.version`; il contratto
  del periodo si trova con `hr.employee._get_contracts` come in OCA payroll 19.0.
- Codice dei permessi nei giorni lavorati: dal tipo di presenza se esiste (come 19), altrimenti `GLOBAL`.
- `payroll.group_payroll_user` implica `hr.group_hr_manager` (prima `hr_contract.group_hr_contract_manager`): la paga
  sulla versione è visibile solo al responsabile HR.
- Test di `payroll` presi da OCA payroll 19.0 (già scritti per `hr.version`); data del test sui due contratti nello
  stesso mese resa indipendente dal giorno.
- `payroll_contract_advantages` e `payroll_hr_public_holidays`: non adeguati, `installable: False`.

Al passaggio a Odoo 19 si torna al ramo `19.0` di OCA.
- Bacheca paghe (`payroll`, menu Bacheca, azione client `payroll_dashboard`) sul modello di quella enterprise: avvisi
  (estendibili ereditando `hr.payroll.dashboard._get_dashboard_warnings`), ultimi batch, costi del datore di lavoro
  per categoria (flag "Mostra nei costi del datore di lavoro" sulla categoria; senza flag NET, DED e COMP),
  andamento dei dipendenti sotto contratto e note a schede (`hr.payroll.note`, per azienda).
