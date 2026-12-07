/**
 * HL7 FHIR R4 Bundle Exporter for CDSS
 * Generates standards-compliant FHIR Diagnostic and RiskAssessment resources
 */

function generateFhirBundle(patientData, predictions) {
  const now = new Date().toISOString();
  const patientId = patientData.id || "PK-BHU-2024-8841";
  const nameParts = (patientData.name || "Tariq Mahmood").split(" ");
  const family = nameParts.length > 1 ? nameParts[nameParts.length - 1] : "";
  const given = nameParts.slice(0, nameParts.length - 1);

  const bundle = {
    resourceType: "Bundle",
    id: "bundle-" + Date.now(),
    type: "document",
    timestamp: now,
    entry: [
      {
        resource: {
          resourceType: "Patient",
          id: patientId,
          identifier: [
            {
              system: "urn:oid:pakistan:nadra:cnic",
              value: patientData.cnic || "35202-4819201-3"
            },
            {
              system: "urn:oid:bhu:punjab:mrn",
              value: patientId
            }
          ],
          active: true,
          name: [
            {
              use: "official",
              family: family,
              given: given
            }
          ],
          gender: (patientData.sex || "male").toLowerCase(),
          birthDate: patientData.dob || "1968-01-01",
          address: [
            {
              line: [patientData.tehsil || "Kasur Rural UC-12"],
              district: "Kasur",
              state: "Punjab",
              country: "Pakistan"
            }
          ]
        }
      },
      {
        resource: {
          resourceType: "Observation",
          id: "obs-vitals-" + Date.now(),
          status: "final",
          category: [
            {
              coding: [{ system: "http://terminology.hl7.org/CodeSystem/observation-category", code: "vital-signs" }]
            }
          ],
          code: {
            coding: [{ system: "http://loinc.org", code: "85354-9", display: "Blood pressure panel" }]
          },
          subject: { reference: "Patient/" + patientId },
          component: [
            {
              code: { coding: [{ system: "http://loinc.org", code: "8480-6", display: "Systolic blood pressure" }] },
              valueQuantity: { value: parseFloat(patientData.sys) || 142, unit: "mmHg" }
            },
            {
              code: { coding: [{ system: "http://loinc.org", code: "8462-4", display: "Diastolic blood pressure" }] },
              valueQuantity: { value: parseFloat(patientData.dia) || 88, unit: "mmHg" }
            }
          ]
        }
      },
      {
        resource: {
          resourceType: "Observation",
          id: "obs-labs-" + Date.now(),
          status: "final",
          code: {
            coding: [{ system: "http://loinc.org", code: "4548-4", display: "Hemoglobin A1c" }]
          },
          subject: { reference: "Patient/" + patientId },
          valueQuantity: { value: parseFloat(patientData.hba1c) || 8.4, unit: "%" }
        }
      },
      {
        resource: {
          resourceType: "RiskAssessment",
          id: "risk-assessment-" + Date.now(),
          status: "final",
          subject: { reference: "Patient/" + patientId },
          occurrenceDateTime: now,
          performer: { display: "Interpretable-CDSS v2.4-CLINICAL Inference Engine" },
          basis: [
            { reference: "Observation/obs-vitals-" + Date.now() },
            { reference: "Observation/obs-labs-" + Date.now() }
          ],
          prediction: (predictions || [
            { name: "Type 2 Diabetes Progression", prob: 0.68, risk: "high", ci: [0.61, 0.74] },
            { name: "Heart Failure Decompensation", prob: 0.32, risk: "moderate", ci: [0.26, 0.38] },
            { name: "10-Year ASCVD Risk", prob: 0.28, risk: "moderate", ci: [0.22, 0.35] },
            { name: "Chronic Kidney Disease Stage 3+", prob: 0.24, risk: "moderate-low", ci: [0.18, 0.31] },
            { name: "Acute ED Deterioration Flag", prob: 0.19, risk: "low", ci: [0.13, 0.25] }
          ]).map(p => ({
            outcome: { text: p.name },
            probabilityDecimal: p.prob,
            probabilityRange: {
              low: { value: p.ci ? p.ci[0] : p.prob * 0.9 },
              high: { value: p.ci ? p.ci[1] : p.prob * 1.1 }
            },
            qualitativeRisk: {
              coding: [{ system: "http://terminology.hl7.org/CodeSystem/risk-probability", code: p.risk }]
            }
          }))
        }
      }
    ]
  };

  return bundle;
}

function downloadFhirBundleFile(patientData, predictions) {
  const bundle = generateFhirBundle(patientData, predictions);
  const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(bundle, null, 2));
  const filename = `FHIR_CDSS_${(patientData.name || "Patient").replace(/\s+/g, "_")}_${new Date().toISOString().slice(0, 10)}.json`;
  
  const downloadAnchor = document.createElement('a');
  downloadAnchor.setAttribute("href", dataStr);
  downloadAnchor.setAttribute("download", filename);
  document.body.appendChild(downloadAnchor);
  downloadAnchor.click();
  downloadAnchor.remove();
}

