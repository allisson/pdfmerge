"""PDF format conversion service using Ghostscript."""

import subprocess
from enum import StrEnum
from pathlib import Path


class PdfFormat(StrEnum):
    """Supported output PDF formats."""

    PDF = "pdf"
    PDF_A = "pdf-a"
    PDF_X_1A = "pdf-x-1a"
    PDF_X_3 = "pdf-x-3"


DEFAULT_TITLE = "merged"


def pdf_text_string(text: str) -> str:
    """Encode *text* as a UTF-16BE hex PDF string, so any title needs no escaping."""
    return "<FEFF" + text.encode("utf-16-be").hex().upper() + ">"


def _with_title(definition: str, title: str) -> str:
    """Prepend the document title: the PDF/X preflight rejects a file without one."""
    return definition.replace(
        "%!\n", f"%!\n[ /Title {pdf_text_string(title)} /DOCINFO pdfmark\n", 1
    )


class ConvertError(Exception):
    """Raised when Ghostscript conversion fails."""

    def __init__(self, message: str, stderr: str = "") -> None:
        super().__init__(message)
        self.stderr = stderr


# Ghostscript device / DPDFSETTINGS options per format
_FORMAT_DEVICE: dict[PdfFormat, str] = {
    PdfFormat.PDF: "pdfwrite",
    PdfFormat.PDF_A: "pdfwrite",
    PdfFormat.PDF_X_1A: "pdfwrite",
    PdfFormat.PDF_X_3: "pdfwrite",
}

# PDF/X requires an OutputIntent: the CMYK SWOP profile from Ghostscript's own
# ICC profile directory (default_cmyk.icc), with the CGATS TR 001 identifier.
_PDFX_OUTPUT_INTENT = """\
/ICCProfile currentuserparams /ICCProfilesDir get (default_cmyk.icc) concatstrings def
[/_objdef {icc_PDFX} /type /stream /OBJ pdfmark
[{icc_PDFX} << /N 4 >> /PUT pdfmark
[{icc_PDFX} ICCProfile (r) file /PUT pdfmark
[/_objdef {OutputIntent_PDFX} /type /dict /OBJ pdfmark
[{OutputIntent_PDFX} <<
  /Type /OutputIntent
  /S /GTS_PDFX
  /OutputCondition (Commercial and specialty printing)
  /OutputConditionIdentifier (CGATS TR 001)
  /RegistryName (http://www.color.org)
  /DestOutputProfile {icc_PDFX}
>> /PUT pdfmark
[{Catalog} <</OutputIntents [ {OutputIntent_PDFX} ]>> /PUT pdfmark
"""

# pdfmark PostScript definition file content per PDF/X variant.
# These files set the required DOCINFO metadata and OutputIntent for PDF/X compliance.
_PDFX1A_DEF_CONTENT = (
    """\
%!
[ /GTS_PDFXVersion (PDF/X-1:2001)
  /GTS_PDFXConformance (PDF/X-1a:2001)
  /Trapped /False
  /DOCINFO pdfmark
"""
    + _PDFX_OUTPUT_INTENT
)

_PDFX3_DEF_CONTENT = (
    """\
%!
[ /GTS_PDFXVersion (PDF/X-3:2002)
  /Trapped /False
  /DOCINFO pdfmark
"""
    + _PDFX_OUTPUT_INTENT
)

# PDF/A requires an OutputIntent, and Ghostscript only writes one when a pdfmark
# file declares it. This embeds the sRGB profile from Ghostscript's own ICC
# profile directory, so no install path is hard-coded.
_PDFA_DEF_CONTENT = """\
%!
/ICCProfile currentuserparams /ICCProfilesDir get (srgb.icc) concatstrings def
[/_objdef {icc_PDFA} /type /stream /OBJ pdfmark
[{icc_PDFA} << /N 3 >> /PUT pdfmark
[{icc_PDFA} ICCProfile (r) file /PUT pdfmark
[/_objdef {OutputIntent_PDFA} /type /dict /OBJ pdfmark
[{OutputIntent_PDFA} <<
  /Type /OutputIntent
  /S /GTS_PDFA1
  /DestOutputProfile {icc_PDFA}
  /OutputConditionIdentifier (sRGB)
>> /PUT pdfmark
[{Catalog} <</OutputIntents [ {OutputIntent_PDFA} ]>> /PUT pdfmark
"""

_PDFX_DEF_CONTENT: dict[PdfFormat, str] = {
    PdfFormat.PDF_X_1A: _PDFX1A_DEF_CONTENT,
    PdfFormat.PDF_X_3: _PDFX3_DEF_CONTENT,
}

# Additional Ghostscript flags for each format
_FORMAT_FLAGS: dict[PdfFormat, list[str]] = {
    PdfFormat.PDF: ["-dCompatibilityLevel=1.7"],
    PdfFormat.PDF_A: [
        "-dPDFA=1",
        "-dPDFACompatibilityPolicy=1",
        "-sProcessColorModel=DeviceRGB",
        "-sColorConversionStrategy=RGB",
    ],
    PdfFormat.PDF_X_1A: [
        "-dPDFX",
        "-sProcessColorModel=DeviceCMYK",
        "-sColorConversionStrategy=CMYK",
    ],
    PdfFormat.PDF_X_3: [
        "-dPDFX",
        "-sColorConversionStrategy=UseDeviceIndependentColor",
    ],
}


class ConvertService:
    """Converts PDF files to a target format using Ghostscript."""

    _OUTPUT_FILENAME = "output.pdf"

    def __init__(self, session_dir: Path) -> None:
        """Initialize with the session directory.

        Args:
            session_dir: Root directory for this session.
        """
        self._session_dir = session_dir

    def _write_pdfx_def(self, fmt: PdfFormat, title: str = DEFAULT_TITLE) -> Path:
        """Generate a PDFX_def.ps PostScript pdfmark definition file for the given PDF/X variant.

        Args:
            fmt: Must be PdfFormat.PDF_X_1A or PdfFormat.PDF_X_3.
            title: Document title written to the PDF metadata.

        Returns:
            Path to the written PDFX_def.ps file in the session directory.
        """
        def_path = self._session_dir / "PDFX_def.ps"
        def_path.write_text(_with_title(_PDFX_DEF_CONTENT[fmt], title), encoding="utf-8")
        return def_path

    def _write_pdfa_def(self, title: str = DEFAULT_TITLE) -> Path:
        """Generate a pdfa_def.ps PostScript pdfmark definition file for PDF/A output.

        Args:
            title: Document title written to the PDF metadata.

        Returns:
            Path to the written pdfa_def.ps file in the session directory.
        """
        def_path = self._session_dir / "pdfa_def.ps"
        def_path.write_text(_with_title(_PDFA_DEF_CONTENT, title), encoding="utf-8")
        return def_path

    def build_command(
        self,
        input_path: Path,
        output_path: Path,
        fmt: PdfFormat,
        title: str = DEFAULT_TITLE,
    ) -> list[str]:
        """Build the Ghostscript command for converting *input_path* to *fmt*.

        For PDF/X and PDF/A formats, writes the required pdfmark definition file
        to the session directory and includes it in the command before the input PDF.

        Args:
            input_path: Path to the merged PDF input.
            output_path: Destination path for the converted file.
            fmt: Target PDF format.
            title: Document title written to the PDF metadata.

        Returns:
            Command list ready for :func:`subprocess.run`.
        """
        device = _FORMAT_DEVICE[fmt]
        extra_flags = _FORMAT_FLAGS.get(fmt, [])

        def_path: Path | None = None
        if fmt in (PdfFormat.PDF_X_1A, PdfFormat.PDF_X_3):
            def_path = self._write_pdfx_def(fmt, title)
        elif fmt == PdfFormat.PDF_A:
            def_path = self._write_pdfa_def(title)

        cmd = [
            "gs",
            "-dBATCH",
            "-dNOPAUSE",
            "-dQUIET",
            f"-sDEVICE={device}",
            f"-sOutputFile={output_path}",
            *extra_flags,
        ]
        if def_path is not None:
            cmd.append(str(def_path))
        cmd.append(str(input_path))
        return cmd

    def convert(
        self,
        input_path: Path,
        fmt: PdfFormat,
        skip_if_pdf: bool = False,
        title: str = DEFAULT_TITLE,
    ) -> Path:
        """Convert *input_path* to the target format.

        Args:
            input_path: Path to the source PDF.
            fmt: Target output format.
            skip_if_pdf: If True and fmt is PDF, return input_path without conversion.
            title: Document title written to the PDF metadata.

        Returns:
            Path to the converted output file.

        Raises:
            ConvertError: If Ghostscript is not found or returns a non-zero exit code.
        """
        if skip_if_pdf and fmt == PdfFormat.PDF:
            return input_path

        output_path = self._session_dir / self._OUTPUT_FILENAME
        cmd = self.build_command(input_path, output_path=output_path, fmt=fmt, title=title)

        try:
            result = subprocess.run(  # noqa: S603
                cmd,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            raise ConvertError(f"Ghostscript (gs) not found — is it installed? ({exc})") from exc

        if result.returncode != 0:
            raise ConvertError(
                f"Ghostscript failed with exit code {result.returncode}",
                stderr=result.stderr or result.stdout,
            )

        return output_path
