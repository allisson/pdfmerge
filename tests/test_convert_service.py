"""Tests for PDF format conversion service (Ghostscript)."""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.services.convert import ConvertError, ConvertService, PdfFormat, pdf_text_string

ALL_FORMATS = [
    PdfFormat.PDF,
    PdfFormat.PDF_A,
    PdfFormat.PDF_X_1A,
    PdfFormat.PDF_X_3,
]


@pytest.fixture()
def session_dir(tmp_path: Path) -> Path:
    d = tmp_path / "session"
    d.mkdir()
    merged = d / "merged.pdf"
    merged.write_bytes(b"%PDF-1.4 merged")
    return d


@pytest.fixture()
def service(session_dir: Path) -> ConvertService:
    return ConvertService(session_dir=session_dir)


SUPPORTED_FORMATS = {
    PdfFormat.PDF,
    PdfFormat.PDF_A,
    PdfFormat.PDF_X_1A,
    PdfFormat.PDF_X_3,
}

UNSUPPORTED_FORMAT_VALUES = {"pdf-x-5", "pdf-x-6", "pdf-vt", "pdf-e"}


class TestPdfFormat:
    def test_all_formats_have_unique_values(self) -> None:
        values = [f.value for f in ALL_FORMATS]
        assert len(values) == len(set(values))

    def test_pdf_format_is_default(self) -> None:
        assert PdfFormat.PDF.value == "pdf"

    def test_enum_contains_only_supported_formats(self) -> None:
        """PdfFormat must contain exactly the formats Ghostscript can produce."""
        assert set(PdfFormat) == SUPPORTED_FORMATS

    def test_unsupported_formats_not_in_enum(self) -> None:
        """PDF/X-5, PDF/X-6, PDF/VT, and PDF/E must not appear in the enum."""
        enum_values = {f.value for f in PdfFormat}
        assert enum_values.isdisjoint(UNSUPPORTED_FORMAT_VALUES)


class TestBuildCommand:
    def test_command_starts_with_gs(self, service: ConvertService, session_dir: Path) -> None:
        cmd = service.build_command(
            input_path=session_dir / "merged.pdf",
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF,
        )
        assert cmd[0] == "gs"

    @pytest.mark.parametrize("fmt", ALL_FORMATS)
    def test_command_built_for_each_format(
        self, service: ConvertService, session_dir: Path, fmt: PdfFormat
    ) -> None:
        cmd = service.build_command(
            input_path=session_dir / "merged.pdf",
            output_path=session_dir / "output.pdf",
            fmt=fmt,
        )
        assert len(cmd) > 3  # non-trivial command
        cmd_str = " ".join(cmd)
        assert str(session_dir / "merged.pdf") in cmd_str
        assert str(session_dir / "output.pdf") in cmd_str

    def test_pdfa_command_includes_pdfa_flag(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd = service.build_command(
            input_path=session_dir / "merged.pdf",
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF_A,
        )
        cmd_str = " ".join(cmd)
        assert "PDFA" in cmd_str or "PDF/A" in cmd_str.upper()

    def test_pdfx_command_includes_pdfx_flag(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd = service.build_command(
            input_path=session_dir / "merged.pdf",
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF_X_1A,
        )
        cmd_str = " ".join(cmd)
        assert "PDFX" in cmd_str or "PDF/X" in cmd_str.upper()

    def test_pdfx1a_def_file_appears_before_input(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        input_path = session_dir / "merged.pdf"
        cmd = service.build_command(
            input_path=input_path,
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF_X_1A,
        )
        def_idx = next(i for i, arg in enumerate(cmd) if arg.endswith("PDFX_def.ps"))
        input_idx = cmd.index(str(input_path))
        assert def_idx < input_idx

    def test_pdfx3_def_file_appears_before_input(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        input_path = session_dir / "merged.pdf"
        cmd = service.build_command(
            input_path=input_path,
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF_X_3,
        )
        def_idx = next(i for i, arg in enumerate(cmd) if arg.endswith("PDFX_def.ps"))
        input_idx = cmd.index(str(input_path))
        assert def_idx < input_idx

    def test_pdfa_def_file_appears_before_input(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        input_path = session_dir / "merged.pdf"
        cmd = service.build_command(
            input_path=input_path,
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF_A,
        )
        def_idx = next(i for i, arg in enumerate(cmd) if arg.endswith("pdfa_def.ps"))
        input_idx = cmd.index(str(input_path))
        assert def_idx < input_idx

    def test_plain_pdf_has_no_def_file_in_command(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd = service.build_command(
            input_path=session_dir / "merged.pdf",
            output_path=session_dir / "output.pdf",
            fmt=PdfFormat.PDF,
        )
        assert not any(arg.endswith(".ps") for arg in cmd)


class TestFormatFlags:
    """Verify that each format uses correct, distinct Ghostscript flags."""

    def _cmd_str(self, service: ConvertService, session_dir: Path, fmt: PdfFormat) -> str:
        cmd = service.build_command(
            input_path=session_dir / "merged.pdf",
            output_path=session_dir / "output.pdf",
            fmt=fmt,
        )
        return " ".join(cmd)

    def test_pdfa_includes_process_color_model_rgb(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_A)
        assert "-sProcessColorModel=DeviceRGB" in cmd_str

    def test_pdfa_includes_compatibility_policy(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_A)
        assert "-dPDFACompatibilityPolicy=1" in cmd_str

    def test_pdfx1a_uses_cmyk_color_model(self, service: ConvertService, session_dir: Path) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_1A)
        assert "-sProcessColorModel=DeviceCMYK" in cmd_str

    def test_pdfx1a_uses_cmyk_color_conversion(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_1A)
        assert "-sColorConversionStrategy=CMYK" in cmd_str

    def test_pdfx3_uses_device_independent_color(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_3)
        assert "-sColorConversionStrategy=UseDeviceIndependentColor" in cmd_str

    def test_pdfx3_does_not_use_cmyk_only(self, service: ConvertService, session_dir: Path) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_3)
        assert "-sColorConversionStrategy=CMYK" not in cmd_str

    def test_pdfx1a_does_not_include_prepress_settings(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_1A)
        assert "-dPDFSETTINGS=/prepress" not in cmd_str

    def test_pdfx3_does_not_include_prepress_settings(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_3)
        assert "-dPDFSETTINGS=/prepress" not in cmd_str

    def test_pdfx3_does_not_specify_output_icc_profile(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        cmd_str = self._cmd_str(service, session_dir, PdfFormat.PDF_X_3)
        assert "-sOutputICCProfile=" not in cmd_str


class TestWritePdfxDef:
    """Verify _write_pdfx_def generates correct pdfmark content for each variant."""

    def test_pdfx1a_def_file_created(self, service: ConvertService) -> None:
        path = service._write_pdfx_def(PdfFormat.PDF_X_1A)
        assert path.exists()
        assert path.name == "PDFX_def.ps"

    def test_pdfx3_def_file_created(self, service: ConvertService) -> None:
        path = service._write_pdfx_def(PdfFormat.PDF_X_3)
        assert path.exists()
        assert path.name == "PDFX_def.ps"

    def test_pdfx1a_includes_gts_pdfx_version(self, service: ConvertService) -> None:
        content = service._write_pdfx_def(PdfFormat.PDF_X_1A).read_text()
        assert "GTS_PDFXVersion" in content
        assert "PDF/X-1:2001" in content

    def test_pdfx1a_includes_conformance(self, service: ConvertService) -> None:
        content = service._write_pdfx_def(PdfFormat.PDF_X_1A).read_text()
        assert "GTS_PDFXConformance" in content
        assert "PDF/X-1a:2001" in content

    def test_pdfx1a_includes_trapped(self, service: ConvertService) -> None:
        content = service._write_pdfx_def(PdfFormat.PDF_X_1A).read_text()
        assert "Trapped" in content

    def test_pdfx3_includes_gts_pdfx_version(self, service: ConvertService) -> None:
        content = service._write_pdfx_def(PdfFormat.PDF_X_3).read_text()
        assert "GTS_PDFXVersion" in content
        assert "PDF/X-3:2002" in content

    def test_pdfx3_includes_trapped(self, service: ConvertService) -> None:
        content = service._write_pdfx_def(PdfFormat.PDF_X_3).read_text()
        assert "Trapped" in content

    @pytest.mark.parametrize("fmt", [PdfFormat.PDF_X_1A, PdfFormat.PDF_X_3])
    def test_pdfx_embeds_swop_output_intent(self, service: ConvertService, fmt: PdfFormat) -> None:
        content = service._write_pdfx_def(fmt).read_text()
        assert "/ICCProfilesDir" in content
        assert "(default_cmyk.icc)" in content
        assert "/S /GTS_PDFX" in content
        assert "/OutputConditionIdentifier (CGATS TR 001)" in content
        assert "[{Catalog} <</OutputIntents" in content


class TestDocumentTitle:
    """The PDF/X preflight rejects a file without a document title."""

    def test_pdf_text_string_is_utf16be_hex_with_bom(self) -> None:
        assert pdf_text_string("Ção (1)") == "<FEFF00C700E3006F0020002800310029>"

    @pytest.mark.parametrize("fmt", [PdfFormat.PDF_X_1A, PdfFormat.PDF_X_3])
    def test_pdfx_def_sets_title(self, service: ConvertService, fmt: PdfFormat) -> None:
        content = service._write_pdfx_def(fmt, "Vol (1)").read_text()
        assert content.startswith(f"%!\n[ /Title {pdf_text_string('Vol (1)')} /DOCINFO pdfmark\n")

    def test_pdfa_def_sets_title(self, service: ConvertService) -> None:
        content = service._write_pdfa_def("Vol (1)").read_text()
        assert content.startswith(f"%!\n[ /Title {pdf_text_string('Vol (1)')} /DOCINFO pdfmark\n")


class TestWritePdfaDef:
    """Verify _write_pdfa_def generates correct pdfmark content for PDF/A."""

    def test_pdfa_def_file_created(self, service: ConvertService) -> None:
        path = service._write_pdfa_def()
        assert path.exists()
        assert path.name == "pdfa_def.ps"

    def test_pdfa_includes_output_intent(self, service: ConvertService) -> None:
        content = service._write_pdfa_def().read_text()
        assert "OutputIntent" in content

    def test_pdfa_includes_output_condition_identifier(self, service: ConvertService) -> None:
        content = service._write_pdfa_def().read_text()
        assert "OutputConditionIdentifier" in content

    def test_pdfa_embeds_srgb_profile_from_ghostscript_icc_dir(
        self, service: ConvertService
    ) -> None:
        content = service._write_pdfa_def().read_text()
        assert "/ICCProfilesDir" in content
        assert "(srgb.icc)" in content
        assert "/DestOutputProfile" in content

    def test_pdfa_links_output_intent_to_catalog(self, service: ConvertService) -> None:
        content = service._write_pdfa_def().read_text()
        assert "/S /GTS_PDFA1" in content
        assert "[{Catalog} <</OutputIntents" in content


@pytest.mark.skipif(shutil.which("gs") is None, reason="Ghostscript (gs) not installed")
class TestOutputIntentWithGhostscript:
    """Run the real Ghostscript to check PDF/A and PDF/X output carry an OutputIntent."""

    def test_pdfa_output_has_srgb_output_intent(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        source = session_dir / "source.pdf"
        subprocess.run(  # noqa: S603
            [  # noqa: S607
                "gs",
                "-q",
                "-dBATCH",
                "-dNOPAUSE",
                "-sDEVICE=pdfwrite",
                f"-sOutputFile={source}",
                "-c",
                "1 0 0 setrgbcolor 72 72 200 200 rectfill showpage",
            ],
            check=True,
        )
        output = service.convert(input_path=source, fmt=PdfFormat.PDF_A)
        pdf = output.read_bytes()
        assert b"/OutputIntents" in pdf
        assert b"/GTS_PDFA1" in pdf

    @pytest.mark.parametrize("fmt", [PdfFormat.PDF_X_1A, PdfFormat.PDF_X_3])
    def test_pdfx_output_has_swop_output_intent(
        self, service: ConvertService, session_dir: Path, fmt: PdfFormat
    ) -> None:
        source = session_dir / "source.pdf"
        subprocess.run(  # noqa: S603
            [  # noqa: S607
                "gs",
                "-q",
                "-dBATCH",
                "-dNOPAUSE",
                "-sDEVICE=pdfwrite",
                f"-sOutputFile={source}",
                "-c",
                "1 0 0 setrgbcolor 72 72 200 200 rectfill showpage",
            ],
            check=True,
        )
        output = service.convert(input_path=source, fmt=fmt, title="Infantil IV - vol 1")
        pdf = output.read_bytes()
        assert b"/OutputIntents" in pdf
        assert b"/GTS_PDFX" in pdf
        # Some Ghostscript versions keep the UTF-16BE title, with octal escapes.
        title = b"Infantil IV - vol 1"
        utf16 = b"\\376\\377" + b"".join(b"\\000" + bytes([c]) for c in title)
        assert b"/Title(" + title + b")" in pdf or b"/Title(" + utf16 + b")" in pdf


class TestConvert:
    def test_convert_calls_subprocess(self, service: ConvertService, session_dir: Path) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            output = service.convert(
                input_path=session_dir / "merged.pdf",
                fmt=PdfFormat.PDF,
            )
            mock_run.assert_called_once()
            assert output.suffix == ".pdf"

    def test_convert_raises_on_failure(self, service: ConvertService, session_dir: Path) -> None:
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "gs error: unknown"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(ConvertError, match="Ghostscript"):
                service.convert(
                    input_path=session_dir / "merged.pdf",
                    fmt=PdfFormat.PDF,
                )

    def test_convert_raises_on_gs_not_found(
        self, service: ConvertService, session_dir: Path
    ) -> None:
        with patch("subprocess.run", side_effect=FileNotFoundError("gs not found")):
            with pytest.raises(ConvertError, match="Ghostscript"):
                service.convert(
                    input_path=session_dir / "merged.pdf",
                    fmt=PdfFormat.PDF,
                )

    def test_pdf_format_skips_conversion(self, service: ConvertService, session_dir: Path) -> None:
        """PDF format (no conversion) should return the input path directly."""
        result = service.convert(
            input_path=session_dir / "merged.pdf",
            fmt=PdfFormat.PDF,
            skip_if_pdf=True,
        )
        assert result == session_dir / "merged.pdf"
