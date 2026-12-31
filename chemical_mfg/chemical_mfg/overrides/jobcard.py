# import frappe
# from frappe.utils import flt

# from erpnext.manufacturing.doctype.job_card.job_card import JobCard


# class CustomJobCard(JobCard):

#     # ==========================================================
#     # DISABLE STRICT STANDARD VALIDATIONS
#     # ==========================================================

#     def validate_completed_qty(self):
#         pass

#     def validate_job_card(self):
#         return

#     def validate_sequence_id(self):
#         return

#     def validate_job_card_qty(self):
#         return

#     # ==========================================================
#     # VALIDATE
#     # ==========================================================

#     def validate(self):
#         """
#         Custom Job Card validation.

#         Keeps the existing Quality Inspection bypass and
#         process-loss behaviour.
#         """

#         try:
#             super().validate()

#         except Exception as e:

#             # --------------------------------------------------
#             # QUALITY INSPECTION BYPASS
#             # --------------------------------------------------

#             if "Could not find Quality Inspection" in str(e):

#                 frappe.msgprint(
#                     "Quality Inspection bypassed"
#                 )

#             else:
#                 raise

#         # ------------------------------------------------------
#         # CHEMICAL MANUFACTURING RULE
#         # ------------------------------------------------------

#         # Process loss is handled separately.
#         # Therefore always keep this as zero.
#         self.process_loss_qty = 0

#     # ==========================================================
#     # MATERIAL TRANSFER VALIDATION - CHEMICAL MFG
#     # ==========================================================

#     def has_short_transferred_material(self):
#         """
#         Chemical Manufacturing Custom Validation.

#         Validate transferred quantity against the actual
#         material selected in Job Card Items.

#         Supports editable/substituted item codes.

#         Example:
#             Work Order Item : P2052
#             Job Card Item   : P2064

#         If the actual Job Card material's required quantity
#         has been fully transferred, this validation passes.

#         The standard overall Job Card transfer quantity
#         validation remains active.
#         """

#         precision = self.precision(
#             "transferred_qty",
#             "items"
#         )

#         for row in self.items or []:

#             required_qty = flt(
#                 row.required_qty,
#                 precision
#             )

#             transferred_qty = flt(
#                 row.transferred_qty,
#                 precision
#             )

#             if transferred_qty < required_qty:
#                 return True

#         return False  

#     # ==========================================================
#     # SUBMIT
#     # ==========================================================

#     def on_submit(self):

#         # ------------------------------------------------------
#         # RUN STANDARD ERPNext SUBMIT
#         # ------------------------------------------------------

#         super().on_submit()

#         # ------------------------------------------------------
#         # CHEMICAL PROCESS LOSS
#         # ------------------------------------------------------

#         self.process_loss_qty = 0

#         # ------------------------------------------------------
#         # UPDATE JOB CARD STATUS
#         # ------------------------------------------------------

#         self.update_job_card_status()

#         # ------------------------------------------------------
#         # SYNC WORK ORDER OPERATION
#         # ------------------------------------------------------

#         self.sync_work_order_operation_from_job_card()

#     # ==========================================================
#     # CANCEL
#     # ==========================================================

#     def on_cancel(self):

#         # ------------------------------------------------------
#         # RUN STANDARD CANCEL FLOW
#         # ------------------------------------------------------

#         super().on_cancel()

#         # ------------------------------------------------------
#         # RE-CALCULATE WORK ORDER OPERATION
#         # ------------------------------------------------------

#         self.sync_work_order_operation_from_job_card()

#     # ==========================================================
#     # UPDATE AFTER SUBMIT
#     # ==========================================================

#     def on_update_after_submit(self):
#         """
#         Handles changes to submitted Job Cards.

#         Example:

#             Job Card completed
#                 ↓
#             Qty/status changed
#                 ↓
#             Work Order Operation recalculated
#         """

#         self.sync_work_order_operation_from_job_card()

#     # ==========================================================
#     # JOB CARD STATUS
#     # ==========================================================

#     def update_job_card_status(self):
#         """
#         Chemical manufacturing Job Card status rule.

#         When:

#             Total Completed Qty >= For Quantity

#         Job Card becomes Completed.
#         """

#         completed = flt(
#             self.total_completed_qty or 0
#         )

#         planned = flt(
#             self.for_quantity or 0
#         )

#         if planned > 0 and completed >= planned:

#             # In-memory update.
#             # The submit transaction persists it.
#             self.status = "Completed"

#     # ==========================================================
#     # JOB CARD -> WORK ORDER OPERATION SYNC
#     # ==========================================================

#     def sync_work_order_operation_from_job_card(self):
#         """
#         Synchronize Job Card information with the
#         corresponding Work Order Operation.

#         Rules:

#             Completed Job Card
#                     ↓
#             Work Order Operation = Completed

#         OR:

#             completed_qty > 0
#                     ↓
#             Work Order Operation = Completed

#         Otherwise:

#             Work Order Operation = Pending
#         """

#         # ------------------------------------------------------
#         # CORRECTIVE JOB CARD
#         # ------------------------------------------------------

#         # Corrective Job Cards do not map directly to the
#         # normal Work Order Operation.
#         #
#         # ERPNext already handles these separately.

#         if getattr(
#             self,
#             "is_corrective_job_card",
#             0
#         ):
#             return

#         # ------------------------------------------------------
#         # NO WORK ORDER
#         # ------------------------------------------------------

#         if not self.work_order:
#             return

#         # ------------------------------------------------------
#         # GET OPERATION ID
#         # ------------------------------------------------------

#         operation_id = self.operation_id

#         # ------------------------------------------------------
#         # RECOVER OPERATION ID IF MISSING
#         # ------------------------------------------------------

#         if not operation_id:

#             if not self.operation:
#                 return

#             operation_id = frappe.db.get_value(
#                 "Work Order Operation",
#                 {
#                     "parent": self.work_order,
#                     "operation": self.operation,
#                 },
#                 "name",
#             )

#             if not operation_id:

#                 frappe.log_error(
#                     title=(
#                         "chemical_mfg: "
#                         "Job Card -> Work Order Operation "
#                         "sync skipped"
#                     ),
#                     message=(
#                         "Job Card {0}: could not resolve "
#                         "Work Order Operation row for "
#                         "Work Order {1}, operation {2}"
#                     ).format(
#                         self.name,
#                         self.work_order,
#                         self.operation,
#                     ),
#                 )

#                 return

#         # ------------------------------------------------------
#         # CHECK OPERATION EXISTS
#         # ------------------------------------------------------

#         if not frappe.db.exists(
#             "Work Order Operation",
#             operation_id,
#         ):

#             frappe.log_error(
#                 title=(
#                     "chemical_mfg: "
#                     "Work Order Operation not found"
#                 ),
#                 message=(
#                     "Job Card {0} references missing "
#                     "operation row {1}"
#                 ).format(
#                     self.name,
#                     operation_id,
#                 ),
#             )

#             return

#         # ------------------------------------------------------
#         # RE-ENTRANCY GUARD
#         # ------------------------------------------------------

#         guard_key = (
#             "chemical_mfg_wo_op_sync::{0}"
#             .format(operation_id)
#         )

#         if frappe.flags.get(guard_key):
#             return

#         frappe.flags[guard_key] = True

#         try:

#             self._recompute_operation_from_job_cards(
#                 operation_id
#             )

#         finally:

#             frappe.flags[guard_key] = False

#     # ==========================================================
#     # RECOMPUTE WORK ORDER OPERATION
#     # ==========================================================

#     def _recompute_operation_from_job_cards(
#         self,
#         operation_id,
#     ):
#         """
#         Recalculate the Work Order Operation from
#         all submitted Job Cards belonging to that
#         operation.

#         This is important when:

#             Multiple Job Cards
#                 ↓
#             Same Operation

#         Example:

#             BATCHING

#             JC-001 = 400 KG
#             JC-002 = 300 KG
#             JC-003 = 250 KG

#             Total = 950 KG
#         """

#         # ------------------------------------------------------
#         # GET ALL SUBMITTED JOB CARDS
#         # ------------------------------------------------------

#         result = frappe.db.sql(
#             """
#             SELECT
#                 COALESCE(
#                     SUM(total_completed_qty),
#                     0
#                 ) AS completed_qty,

#                 SUM(
#                     CASE
#                         WHEN status = 'Completed'
#                         THEN 1
#                         ELSE 0
#                     END
#                 ) AS completed_cards

#             FROM `tabJob Card`

#             WHERE
#                 docstatus = 1

#                 AND work_order = %s

#                 AND operation_id = %s

#                 AND IFNULL(
#                     is_corrective_job_card,
#                     0
#                 ) = 0
#             """,
#             (
#                 self.work_order,
#                 operation_id,
#             ),
#             as_dict=True,
#         )

#         # ------------------------------------------------------
#         # RESULT
#         # ------------------------------------------------------

#         row = (
#             result[0]
#             if result
#             else {}
#         )

#         completed_qty = flt(
#             row.get("completed_qty")
#         )

#         has_completed_job_card = (
#             flt(
#                 row.get("completed_cards")
#             ) > 0
#         )

#         # ------------------------------------------------------
#         # DETERMINE OPERATION STATUS
#         # ------------------------------------------------------

#         if (
#             has_completed_job_card
#             or completed_qty > 0
#         ):

#             new_status = "Completed"

#         else:

#             new_status = "Pending"

#         # ------------------------------------------------------
#         # UPDATE WORK ORDER OPERATION
#         # ------------------------------------------------------

#         frappe.db.set_value(
#             "Work Order Operation",
#             operation_id,
#             {
#                 "completed_qty": completed_qty,
#                 "status": new_status,
#             },
#             update_modified=False,
#         )




import frappe
from frappe.utils import flt

from erpnext.manufacturing.doctype.job_card.job_card import JobCard


class CustomJobCard(JobCard):

    # ==========================================================
    # DISABLE STRICT STANDARD VALIDATIONS
    # ==========================================================

    def validate_completed_qty(self):
        pass

    def validate_job_card(self):
        return

    def validate_sequence_id(self):
        return

    def validate_job_card_qty(self):
        return

    def validate_input_from_previous_operations(self):
        """Keep the chemical manufacturing quantity flow on opted-in sites."""
        if frappe.conf.get(
            "chemical_mfg_skip_previous_operation_input_validation"
        ):
            return

        return super().validate_input_from_previous_operations()

    # ==========================================================
    # VALIDATE
    # ==========================================================

    def validate(self):
        """
        Custom Job Card validation.

        Keeps the existing Quality Inspection bypass and
        process-loss behaviour.
        """

        try:
            super().validate()

        except Exception as e:

            # --------------------------------------------------
            # QUALITY INSPECTION BYPASS
            # --------------------------------------------------

            if "Could not find Quality Inspection" in str(e):

                frappe.msgprint(
                    "Quality Inspection bypassed"
                )

            else:
                raise

        # ------------------------------------------------------
        # CHEMICAL MANUFACTURING RULE
        # ------------------------------------------------------

        # Process loss is handled separately.
        # Therefore always keep this as zero.
        self.process_loss_qty = 0

    # ==========================================================
    # MATERIAL TRANSFER VALIDATION - CHEMICAL MFG
    # ==========================================================

    def has_short_transferred_material(self):
        """
        Chemical Manufacturing Custom Validation.

        Validate transferred quantity against the actual
        material selected in Job Card Items.

        Supports editable/substituted item codes.

        Example:
            Work Order Item : P2052
            Job Card Item   : P2064

        If the actual Job Card material's required quantity
        has been fully transferred, this validation passes.

        The standard overall Job Card transfer quantity
        validation remains active.
        """

        precision = self.precision(
            "transferred_qty",
            "items"
        )

        for row in self.items or []:

            required_qty = flt(
                row.required_qty,
                precision
            )

            transferred_qty = flt(
                row.transferred_qty,
                precision
            )

            if transferred_qty < required_qty:
                return True

        return False  

    # ==========================================================
    # SUBMIT
    # ==========================================================

    def on_submit(self):

        # ------------------------------------------------------
        # RUN STANDARD ERPNext SUBMIT
        # ------------------------------------------------------

        super().on_submit()

        # ------------------------------------------------------
        # CHEMICAL PROCESS LOSS
        # ------------------------------------------------------

        self.process_loss_qty = 0

        # ------------------------------------------------------
        # UPDATE JOB CARD STATUS
        # ------------------------------------------------------

        self.update_job_card_status()

        # ------------------------------------------------------
        # SYNC WORK ORDER OPERATION
        # ------------------------------------------------------

        self.sync_work_order_operation_from_job_card()

    # ==========================================================
    # CANCEL
    # ==========================================================

    def on_cancel(self):

        # ------------------------------------------------------
        # RUN STANDARD CANCEL FLOW
        # ------------------------------------------------------

        super().on_cancel()

        # ------------------------------------------------------
        # RE-CALCULATE WORK ORDER OPERATION
        # ------------------------------------------------------

        self.sync_work_order_operation_from_job_card()

    # ==========================================================
    # UPDATE AFTER SUBMIT
    # ==========================================================

    def on_update_after_submit(self):
        """
        Handles changes to submitted Job Cards.

        Example:

            Job Card completed
                ↓
            Qty/status changed
                ↓
            Work Order Operation recalculated
        """

        self.sync_work_order_operation_from_job_card()

    # ==========================================================
    # JOB CARD STATUS
    # ==========================================================

    def update_job_card_status(self):
        """
        Chemical manufacturing Job Card status rule.

        When:

            Total Completed Qty >= For Quantity

        Job Card becomes Completed.
        """

        completed = flt(
            self.total_completed_qty or 0
        )

        planned = flt(
            self.for_quantity or 0
        )

        if planned > 0 and completed >= planned:

            # In-memory update.
            # The submit transaction persists it.
            self.status = "Completed"

    # ==========================================================
    # JOB CARD -> WORK ORDER OPERATION SYNC
    # ==========================================================

    def sync_work_order_operation_from_job_card(self):
        """
        Synchronize Job Card information with the
        corresponding Work Order Operation.

        Rules:

            Completed Job Card
                    ↓
            Work Order Operation = Completed

        OR:

            completed_qty > 0
                    ↓
            Work Order Operation = Completed

        Otherwise:

            Work Order Operation = Pending
        """

        # ------------------------------------------------------
        # CORRECTIVE JOB CARD
        # ------------------------------------------------------

        # Corrective Job Cards do not map directly to the
        # normal Work Order Operation.
        #
        # ERPNext already handles these separately.

        if getattr(
            self,
            "is_corrective_job_card",
            0
        ):
            return

        # ------------------------------------------------------
        # NO WORK ORDER
        # ------------------------------------------------------

        if not self.work_order:
            return

        # ------------------------------------------------------
        # GET OPERATION ID
        # ------------------------------------------------------

        operation_id = self.operation_id

        # ------------------------------------------------------
        # RECOVER OPERATION ID IF MISSING
        # ------------------------------------------------------

        if not operation_id:

            if not self.operation:
                return

            operation_id = frappe.db.get_value(
                "Work Order Operation",
                {
                    "parent": self.work_order,
                    "operation": self.operation,
                },
                "name",
            )

            if not operation_id:

                frappe.log_error(
                    title=(
                        "chemical_mfg: "
                        "Job Card -> Work Order Operation "
                        "sync skipped"
                    ),
                    message=(
                        "Job Card {0}: could not resolve "
                        "Work Order Operation row for "
                        "Work Order {1}, operation {2}"
                    ).format(
                        self.name,
                        self.work_order,
                        self.operation,
                    ),
                )

                return

        # ------------------------------------------------------
        # CHECK OPERATION EXISTS
        # ------------------------------------------------------

        if not frappe.db.exists(
            "Work Order Operation",
            operation_id,
        ):

            frappe.log_error(
                title=(
                    "chemical_mfg: "
                    "Work Order Operation not found"
                ),
                message=(
                    "Job Card {0} references missing "
                    "operation row {1}"
                ).format(
                    self.name,
                    operation_id,
                ),
            )

            return

        # ------------------------------------------------------
        # RE-ENTRANCY GUARD
        # ------------------------------------------------------

        guard_key = (
            "chemical_mfg_wo_op_sync::{0}"
            .format(operation_id)
        )

        if frappe.flags.get(guard_key):
            return

        frappe.flags[guard_key] = True

        try:

            self._recompute_operation_from_job_cards(
                operation_id
            )

        finally:

            frappe.flags[guard_key] = False

    # ==========================================================
    # RECOMPUTE WORK ORDER OPERATION
    # ==========================================================

    def _recompute_operation_from_job_cards(
        self,
        operation_id,
    ):
        """
        Recalculate the Work Order Operation from
        all submitted Job Cards belonging to that
        operation.

        This is important when:

            Multiple Job Cards
                ↓
            Same Operation

        Example:

            BATCHING

            JC-001 = 400 KG
            JC-002 = 300 KG
            JC-003 = 250 KG

            Total = 950 KG
        """

        # ------------------------------------------------------
        # GET ALL SUBMITTED JOB CARDS
        # ------------------------------------------------------

        result = frappe.db.sql(
            """
            SELECT
                COALESCE(
                    SUM(total_completed_qty),
                    0
                ) AS completed_qty,

                SUM(
                    CASE
                        WHEN status = 'Completed'
                        THEN 1
                        ELSE 0
                    END
                ) AS completed_cards

            FROM `tabJob Card`

            WHERE
                docstatus = 1

                AND work_order = %s

                AND operation_id = %s

                AND IFNULL(
                    is_corrective_job_card,
                    0
                ) = 0
            """,
            (
                self.work_order,
                operation_id,
            ),
            as_dict=True,
        )

        # ------------------------------------------------------
        # RESULT
        # ------------------------------------------------------

        row = (
            result[0]
            if result
            else {}
        )

        completed_qty = flt(
            row.get("completed_qty")
        )

        has_completed_job_card = (
            flt(
                row.get("completed_cards")
            ) > 0
        )

        # ------------------------------------------------------
        # DETERMINE OPERATION STATUS
        # ------------------------------------------------------

        if (
            has_completed_job_card
            or completed_qty > 0
        ):

            new_status = "Completed"

        else:

            new_status = "Pending"

        # ------------------------------------------------------
        # UPDATE WORK ORDER OPERATION
        # ------------------------------------------------------

        frappe.db.set_value(
            "Work Order Operation",
            operation_id,
            {
                "completed_qty": completed_qty,
                "status": new_status,
            },
            update_modified=False,
        )