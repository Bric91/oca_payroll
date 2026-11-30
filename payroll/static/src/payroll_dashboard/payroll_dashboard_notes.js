import {ConfirmationDialog} from "@web/core/confirmation_dialog/confirmation_dialog";
import {_t} from "@web/core/l10n/translation";
import {useAutofocus, useService} from "@web/core/utils/hooks";
import {Record} from "@web/model/record";
import {Field} from "@web/views/fields/field";
import {Component, onWillUnmount, useExternalListener, useState} from "@odoo/owl";

/** Note della bacheca: una scheda per nota (``hr.payroll.note``), testo HTML modificabile sul posto. */
export class PayrollDashboardNotes extends Component {
    static template = "payroll.PayrollDashboardNotes";
    static components = {Record, Field};
    static props = {notes: Array};

    setup() {
        this.orm = useService("orm");
        this.dialog = useService("dialog");
        this.state = useState({
            notes: this.props.notes.map((note) => ({id: note.id, name: note.name})),
            activeId: this.props.notes[0]?.id || false,
            editingId: false,
        });
        // nota aperta; oggetto condiviso perché setRecord è chiamato dal template (``this`` = contesto di rendering)
        this.current = {record: null};
        useAutofocus({selectAll: true});
        useExternalListener(window, "beforeunload", () =>
            this.current.record?.urgentSave()
        );
        onWillUnmount(() => this.saveNote());
    }

    /** Record della nota aperta, dallo slot di ``Record``: serve a salvarla. */
    setRecord(record) {
        this.current.record = record;
    }

    /** Salva la nota aperta: ``save`` chiede prima all'editor HTML di consegnare le modifiche. */
    async saveNote() {
        await this.current.record?.save();
    }

    async selectNote(note) {
        if (note.id === this.state.activeId) {
            return;
        }
        await this.saveNote();
        this.current.record = null;
        this.state.activeId = note.id;
    }

    async addNote() {
        await this.saveNote();
        const name = _t("Note");
        const [id] = await this.orm.create("hr.payroll.note", [{name}]);
        this.state.notes.push({id, name});
        this.current.record = null;
        this.state.activeId = id;
        this.state.editingId = id;
    }

    startRename(note) {
        this.state.editingId = note.id;
    }

    async renameNote(note, ev) {
        const name = ev.target.value.trim();
        this.state.editingId = false;
        if (name && name !== note.name) {
            note.name = name;
            await this.orm.write("hr.payroll.note", [note.id], {name});
        }
    }

    onRenameKeydown(note, ev) {
        if (ev.key === "Enter") {
            ev.target.blur();
        } else if (ev.key === "Escape") {
            ev.target.value = note.name;
            ev.target.blur();
        }
    }

    deleteNote(note) {
        this.dialog.add(ConfirmationDialog, {
            body: _t('Delete the note "%s"?', note.name),
            confirmLabel: _t("Delete"),
            confirm: async () => {
                await this.orm.unlink("hr.payroll.note", [note.id]);
                const index = this.state.notes.indexOf(note);
                this.state.notes.splice(index, 1);
                if (this.state.activeId === note.id) {
                    this.current.record = null;
                    this.state.activeId = this.state.notes[0]?.id || false;
                }
            },
            cancel: () => {},
        });
    }
}
