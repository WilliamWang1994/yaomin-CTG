"""Phase A unit tests against the internal virtual report (Tables 3-12)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from ctg_ai.curve_fit import DoseNotReached, interpolate_threshold, threshold_dose
from ctg_ai.metrics import biomass, fold_change, gr, igr, ndr, relative_viability
from ctg_ai.qc import coefficient_of_variation, evaluate_plate_qc, z_prime
from ctg_ai.rules import ModeOfAction, SensitivityGrade, interpret_joint, mode_from_igr
from ctg_ai.virtual_report import (
    DRUGS,
    F_KILL,
    F_VEHICLE,
    PACLITAXEL_100NM_F,
    PACLITAXEL_100NM_IGR,
    TABLE3,
    TABLE4,
)


class TestIgrVirtualReport:
    def test_paclitaxel_100nm_hand_check(self):
        # Key-formula file section 4: F=0.38, Fv=2.80, Fk=0.15 => iGR=-0.73
        value = igr(PACLITAXEL_100NM_F, F_VEHICLE, F_KILL)
        assert value == pytest.approx(-0.73, abs=0.005)
        assert value == pytest.approx(PACLITAXEL_100NM_IGR, abs=0.005)

    @pytest.mark.parametrize("drug_name, points", DRUGS.items())
    def test_tables_7_to_11(self, drug_name, points):
        for point in points:
            got = igr(point.fold, F_VEHICLE, F_KILL)
            assert got == pytest.approx(point.igr, abs=0.015), (
                f"{drug_name} {point.concentration}{point.unit}: "
                f"F={point.fold} expected iGR={point.igr}, got {got}"
            )

    def test_arrest_at_f_equals_one(self):
        assert igr(1.0, F_VEHICLE, F_KILL) == pytest.approx(0.0)

    def test_vehicle_maps_to_one(self):
        assert igr(F_VEHICLE, F_VEHICLE, F_KILL) == pytest.approx(1.0)

    def test_kill_maps_to_minus_one(self):
        assert igr(F_KILL, F_VEHICLE, F_KILL) == pytest.approx(-1.0)


class TestRelativeViabilityAndBiomass:
    def test_rv_is_not_a_kill_call(self):
        # Technical-path Table 1: drug A arrest 33% vs drug B kill 17%.
        assert relative_viability(1.0, 3.0) == pytest.approx(1.0 / 3.0)
        assert relative_viability(0.5, 3.0) == pytest.approx(0.5 / 3.0)

    def test_fold_change(self):
        assert fold_change(0.38, 1.0) == pytest.approx(0.38)

    def test_biomass_hard_live_mask(self):
        areas = [10.0, 20.0, 5.0]
        live = [1.0, 0.0, 1.0]
        assert biomass(areas, live) == pytest.approx(15.0)


class TestGrNdrComparison:
    def test_gr_underestimates_fast_grower_kill(self):
        # Paclitaxel 100 nM: iGR=-0.73; GR is milder because control grew 2.8x
        # and GR has no kill control (NOGR / formula-file note).
        gr_value = gr(0.38, 1.0, 2.80)
        igr_value = igr(0.38, F_VEHICLE, F_KILL)
        assert gr_value > igr_value
        assert gr_value == pytest.approx(math.pow(2, math.log2(0.38) / math.log2(2.80)) - 1)

    def test_ndr_vehicle_is_one_kill_control_is_zero(self):
        assert ndr(F_VEHICLE, F_VEHICLE, F_KILL) == pytest.approx(1.0)
        assert ndr(F_KILL, F_VEHICLE, F_KILL) == pytest.approx(0.0)

    def test_ndr_clips_to_unit_interval(self):
        # Fold below kill control would go negative before clip if extreme.
        assert ndr(0.05, F_VEHICLE, F_KILL) >= -1.0
        assert ndr(10.0, F_VEHICLE, F_KILL) <= 1.0


class TestCurveFit:
    def test_five_fu_ic50_not_reached(self):
        points = DRUGS["5-fu"]
        conc = [p.concentration for p in points]
        rv = [p.ctg_rv for p in points]
        result = threshold_dose(conc, rv, target=0.5)
        assert isinstance(result, DoseNotReached)
        assert result.max_concentration == pytest.approx(80.0)

    def test_erlotinib_ic50_and_igr50_not_reached(self):
        points = DRUGS["erlotinib"]
        conc = [p.concentration for p in points]
        rv = [p.ctg_rv for p in points]
        igrs = [p.igr for p in points]
        ic50 = threshold_dose(conc, rv, target=0.5)
        igr50 = threshold_dose(conc, igrs, target=0.5)
        assert isinstance(ic50, DoseNotReached)
        assert isinstance(igr50, DoseNotReached)

    def test_oxaliplatin_ic50_near_6uM(self):
        points = DRUGS["oxaliplatin"]
        conc = [p.concentration for p in points]
        rv = [p.ctg_rv for p in points]
        ic50 = threshold_dose(conc, rv, target=0.5)
        assert not isinstance(ic50, DoseNotReached)
        assert 3.0 < ic50 < 10.0

    def test_paclitaxel_ic50_and_igr50_in_range(self):
        points = DRUGS["paclitaxel"]
        conc = [p.concentration for p in points]
        rv = [p.ctg_rv for p in points]
        igrs = [p.igr for p in points]
        ic50 = threshold_dose(conc, rv, target=0.5)
        igr50 = threshold_dose(conc, igrs, target=0.5)
        assert not isinstance(ic50, DoseNotReached)
        assert not isinstance(igr50, DoseNotReached)
        # Table 4: IC50 11.8 nM, iGR50 7.6 nM -- interpolation/Hill nearby.
        assert 3.0 < ic50 < 30.0
        assert 3.0 < igr50 < 30.0
        assert igr50 < ic50

    def test_five_fu_igr50_reached_inside_range(self):
        points = DRUGS["5-fu"]
        conc = [p.concentration for p in points]
        igrs = [p.igr for p in points]
        igr50 = threshold_dose(conc, igrs, target=0.5)
        assert not isinstance(igr50, DoseNotReached)
        # Table 4: iGR50 ~ 27 uM (between 20 uM iGR=0.59 and 40 uM iGR=0.44).
        assert 20.0 < igr50 < 40.0

    def test_interpolation_str(self):
        result = interpolate_threshold([1.0, 10.0], [0.8, 0.8], target=0.5)
        assert isinstance(result, DoseNotReached)
        assert str(result).startswith(">")


class TestQC:
    def test_virtual_table3_passes(self):
        qc = evaluate_plate_qc(**TABLE3)
        assert qc.passed
        assert qc.failures == ()

    def test_low_vehicle_growth_fails(self):
        qc = evaluate_plate_qc(**{**TABLE3, "vehicle_fold": 1.10})
        assert not qc.passed
        assert "vehicle_fold" in qc.failures

    def test_z_prime_and_cv_formulas(self):
        high = np.array([100.0, 102.0, 98.0])
        low = np.array([10.0, 12.0, 8.0])
        z = z_prime(high, low)
        assert z > 0.5
        assert 0.0 < coefficient_of_variation(high) < 0.15


class TestRules:
    def test_table2_mode_bins_match_dose_tables(self):
        for drug_name, points in DRUGS.items():
            for point in points:
                call = interpret_joint(point.igr)
                assert call.mode_zh == point.mode_zh, (
                    f"{drug_name} {point.concentration}: iGR={point.igr} "
                    f"expected {point.mode_zh}, got {call.mode_zh}"
                )
                mode, _rule = mode_from_igr(point.igr)
                assert call.mode is mode

    def test_oxaliplatin_is_not_net_kill(self):
        # Work-guide gold standard + Table 4 / Table 12.
        spec = TABLE4["oxaliplatin"]
        call = interpret_joint(
            spec["min_igr"],
            ctg_relative_viability=spec["top_ctg_rv"],
            death_like_fraction=spec["death_like"],
        )
        assert call.mode is ModeOfAction.NEAR_COMPLETE_ARREST
        assert call.mode is not ModeOfAction.NET_KILL
        assert call.sensitivity is SensitivityGrade.SENSITIVE_INHIBITORY
        assert "JOINT_CORRECT_CTG_NOT_KILL" in call.triggered_rule_ids
        assert call.rule_id == "JOINT_CORRECT_CTG_NOT_KILL"
        payload = call.to_dict()
        assert payload["rule_id"] == "JOINT_CORRECT_CTG_NOT_KILL"

    def test_paclitaxel_is_highly_sensitive_net_kill(self):
        spec = TABLE4["paclitaxel"]
        call = interpret_joint(
            spec["min_igr"],
            ctg_relative_viability=spec["top_ctg_rv"],
            death_like_fraction=spec["death_like"],
        )
        assert call.mode is ModeOfAction.NET_KILL
        assert call.sensitivity is SensitivityGrade.HIGHLY_SENSITIVE

    def test_gemcitabine_sensitive_partial_kill(self):
        spec = TABLE4["gemcitabine"]
        call = interpret_joint(
            spec["min_igr"],
            ctg_relative_viability=spec["top_ctg_rv"],
            death_like_fraction=spec["death_like"],
        )
        assert call.mode is ModeOfAction.NET_KILL
        assert call.sensitivity is SensitivityGrade.SENSITIVE

    def test_five_fu_moderate_not_kill(self):
        spec = TABLE4["5-fu"]
        call = interpret_joint(
            spec["min_igr"],
            ctg_relative_viability=spec["top_ctg_rv"],
            death_like_fraction=spec["death_like"],
        )
        assert call.mode is ModeOfAction.GROWTH_RATE_INHIBITION
        assert call.sensitivity is SensitivityGrade.MODERATELY_SENSITIVE
        assert call.mode is not ModeOfAction.NET_KILL

    def test_erlotinib_low_sensitive(self):
        spec = TABLE4["erlotinib"]
        call = interpret_joint(
            spec["min_igr"],
            ctg_relative_viability=spec["top_ctg_rv"],
            death_like_fraction=spec["death_like"],
        )
        assert call.mode is ModeOfAction.GROWTH_RATE_INHIBITION
        assert call.sensitivity is SensitivityGrade.LOW_SENSITIVE_RESISTANT

    def test_drug_a_arrest_vs_drug_b_kill(self):
        # Same-well T0 is required: both look "sensitive" on CTG RV alone.
        vehicle_end = 3.0
        drug_a_f = 1.0  # arrest, CTG RV 33%
        drug_b_f = 0.5  # net kill, CTG RV 17%
        a = interpret_joint(
            igr(drug_a_f, 3.0, 0.15),
            ctg_relative_viability=relative_viability(1.0, vehicle_end),
            death_like_fraction=0.05,
        )
        b = interpret_joint(
            igr(drug_b_f, 3.0, 0.15),
            ctg_relative_viability=relative_viability(0.5, vehicle_end),
            death_like_fraction=0.40,
        )
        assert a.mode is ModeOfAction.NEAR_COMPLETE_ARREST
        assert b.mode is ModeOfAction.NET_KILL
        assert a.sensitivity is SensitivityGrade.SENSITIVE_INHIBITORY
        assert b.sensitivity in {
            SensitivityGrade.SENSITIVE,
            SensitivityGrade.HIGHLY_SENSITIVE,
        }
