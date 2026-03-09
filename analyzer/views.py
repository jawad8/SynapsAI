import logging
import os
import shutil

from django.conf import settings
from django.contrib.auth.models import User

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, AllowAny

from .models import Contract, Clause
from .serializers import ContractUploadSerializer, ContractSerializer

from .services.text_extractor import TextExtractor
from .services.clause_segmenter import ClauseSegmenter
from .services.clause_categorizer import ClauseCategorizer
from .services.risk_engine import RiskEngine
from .services.llm_service import OllamaService
from .services.missing_clause_detector import MissingClauseDetector
from .services.docx_to_pdf import convert_docx_to_pdf

logger = logging.getLogger(__name__)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")

        if not username or not password:
            return Response({"error": "Username and password required"}, status=400)

        if User.objects.filter(username=username).exists():
            return Response({"error": "Username already exists"}, status=400)

        User.objects.create_user(username=username, password=password)
        return Response({"message": "User created successfully"}, status=201)


class ContractUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ContractUploadSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        contract = serializer.save(user=request.user)

        try:
            # ------------------------------------------------------------------
            # Create per-contract directory
            # media/contracts/<contract_id>/
            # ------------------------------------------------------------------
            base_dir = os.path.join(settings.MEDIA_ROOT, "contracts", str(contract.id))
            os.makedirs(base_dir, exist_ok=True)

            # ------------------------------------------------------------------
            # Move original uploaded file into folder
            # ------------------------------------------------------------------
            original_ext = os.path.splitext(contract.file.name)[1].lower()
            original_filename = f"original{original_ext}"
            original_abs_path = os.path.join(base_dir, original_filename)

            shutil.move(contract.file.path, original_abs_path)

            relative_original_path = os.path.relpath(original_abs_path, settings.MEDIA_ROOT)
            relative_original_path = relative_original_path.replace("\\", "/")

            contract.file.name = relative_original_path
            contract.save(update_fields=["file"])

            # ------------------------------------------------------------------
            # DOCX → PDF conversion (if needed)
            # ------------------------------------------------------------------
            pdf_abs_path = None
            if original_ext == ".docx":
                pdf_abs_path = convert_docx_to_pdf(
                    docx_abs_path=original_abs_path,
                    output_dir=base_dir,
                )

                relative_pdf_path = os.path.relpath(pdf_abs_path, settings.MEDIA_ROOT)
                relative_pdf_path = relative_pdf_path.replace("\\", "/")

                contract.pdf_file.name = relative_pdf_path
                contract.save(update_fields=["pdf_file"])

            # ------------------------------------------------------------------
            # Text extraction (PDF preferred, fallback to original)
            # ------------------------------------------------------------------
            extract_path = pdf_abs_path if pdf_abs_path else original_abs_path
            text = TextExtractor.extract_text(extract_path)

            segmented = ClauseSegmenter.segment(text, merge_heading=True)

            clause_results = []
            seen_categories = []

            for seg in segmented:
                clause_text = seg["text"]
                confidence = seg.get("confidence")

                category = ClauseCategorizer.categorize(clause_text)
                seen_categories.append(category)

                risk_data = RiskEngine.evaluate_clause(clause_text, category)

                explanation = None
                if risk_data["risk_level"] in ["Medium", "High"]:
                    explanation = OllamaService.generate_explanation(
                        clause_text,
                        risk_data["reason"],
                    )

                Clause.objects.create(
                    contract=contract,
                    text=clause_text,
                    category=category,
                    risk_level=risk_data["risk_level"],
                    risk_score=risk_data["risk_score"],
                    risk_reason=risk_data["reason"],
                    confidence_score=confidence,
                    explanation=explanation,
                )

                clause_results.append(risk_data)

            total_score, overall_risk = RiskEngine.calculate_contract_risk(clause_results)
            missing = MissingClauseDetector.detect(seen_categories)

            contract.risk_score = total_score
            contract.overall_risk = overall_risk
            contract.missing_clauses = missing
            contract.save()

            return Response(
                {"message": "Contract uploaded successfully", "contract_id": contract.id},
                status=201,
            )

        except Exception as e:
            logger.exception("Upload failed, rolling back")

            # Cleanup entire folder
            try:
                shutil.rmtree(os.path.join(settings.MEDIA_ROOT, "contracts", str(contract.id)))
            except Exception:
                pass

            contract.delete()
            return Response({"error": str(e)}, status=500)


class ContractListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        contracts = Contract.objects.filter(user=request.user).order_by("-uploaded_at")
        return Response(
            [
                {
                    "id": c.id,
                    "name": c.name,
                    "risk_score": c.risk_score,
                    "overall_risk": c.overall_risk,
                }
                for c in contracts
            ]
        )


class ContractDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, contract_id):
        try:
            contract = Contract.objects.get(id=contract_id, user=request.user)
        except Contract.DoesNotExist:
            return Response({"error": "Not found"}, status=404)

        serializer = ContractSerializer(contract, context={"request": request})
        clauses = contract.clauses.all()

        return Response(
            {
                "contract": serializer.data,
                "analytics": {
                    "risk_distribution": {
                        "High": clauses.filter(risk_level="High").count(),
                        "Medium": clauses.filter(risk_level="Medium").count(),
                        "Low": clauses.filter(risk_level="Low").count(),
                    },
                    "high_risk_clause_count": clauses.filter(risk_level="High").count(),
                },
            }
        )

    def delete(self, request, contract_id):
        try:
            contract = Contract.objects.get(id=contract_id, user=request.user)
        except Contract.DoesNotExist:
            return Response({"error": "Not found"}, status=404)

        folder = os.path.join(settings.MEDIA_ROOT, "contracts", str(contract.id))
        try:
            shutil.rmtree(folder)
        except Exception:
            pass

        contract.delete()
        return Response(status=204)