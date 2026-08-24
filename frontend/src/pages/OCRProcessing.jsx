import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import Sidebar from '../components/Sidebar'
import Header from '../components/Header'
import { uploadReport, confirmReport, fetchPatients } from '../api/client'

export default function OCRProcessing() {
  const navigate = useNavigate()
  
  // State 1: Upload
  const [file, setFile] = useState(null)
  const [patients, setPatients] = useState([])
  const [selectedPatientId, setSelectedPatientId] = useState('')
  
  // State 2: Verification
  const [step, setStep] = useState(1) // 1: Upload, 2: Verification, 3: Success
  const [isUploading, setIsUploading] = useState(false)
  const [ocrData, setOcrData] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  
  // Verification form state
  const [formData, setFormData] = useState({})
  const [isSaving, setIsSaving] = useState(false)
  const [saveError, setSaveError] = useState(null)

  useEffect(() => {
    fetchPatients().then(setPatients).catch(console.error)
  }, [])

  const handleFileDrop = (e) => {
    e.preventDefault()
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0]
      setFile(droppedFile)
      setPreviewUrl(URL.createObjectURL(droppedFile))
    }
  }

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0]
      setFile(selectedFile)
      setPreviewUrl(URL.createObjectURL(selectedFile))
    }
  }

  const handleUploadSubmit = async (e) => {
    e.preventDefault()
    if (!file) return

    setIsUploading(true)
    try {
      const data = await uploadReport(file)
      setOcrData(data)
      setFormData({
        patient_name: selectedPatientId ? patients.find(p => p.id === selectedPatientId)?.name : (data.extracted_patient_name || ''),
        report_date: data.extracted_report_date || '',
        report_type: data.extracted_report_type || 'other',
        doctor_name: data.extracted_doctor_name || '',
        facility_name: data.extracted_facility_name || '',
        report_patient_id: data.extracted_patient_id || '',
        report_age: data.extracted_age || '',
        report_gender: data.extracted_gender || '',
        observations: data.observations || [],
        impression: data.impression || [],
        advice: data.advice || [],
      })
      setStep(2)
    } catch (err) {
      alert(err.message)
    } finally {
      setIsUploading(false)
    }
  }

  const handleConfirm = async (e) => {
    e.preventDefault()
    setIsSaving(true)
    setSaveError(null)
    
    try {
      const payload = {
        temp_id: ocrData.temp_id,
        patient_id: selectedPatientId || null,
        patient_name: formData.patient_name,
        report_type: formData.report_type,
        report_date: formData.report_date,
        doctor_name: formData.doctor_name,
        facility_name: formData.facility_name,
        raw_text: ocrData.raw_text,
        report_patient_id: formData.report_patient_id || null,
        report_age: formData.report_age || null,
        report_gender: formData.report_gender || null,
        observations: formData.observations?.length ? formData.observations : null,
        impression: formData.impression?.length ? formData.impression : null,
        advice: formData.advice?.length ? formData.advice : null,
      }
      
      const response = await confirmReport(payload)
      // Navigate to patient profile on success
      navigate(`/patients/${response.patient_id}`)
    } catch (err) {
      setSaveError(err.message)
      setIsSaving(false)
    }
  }

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <div className="flex-1 ml-[260px] flex flex-col">
        <Header />
        
        {step === 1 && (
          <div className="flex-1 flex flex-col items-center justify-center p-xl">
            <h2 className="text-2xl font-bold mb-lg">Upload Medical Report</h2>
            <form onSubmit={handleUploadSubmit} className="bg-white p-xl rounded-xl border border-outline w-full max-w-2xl space-y-lg shadow-sm">
              <div 
                className="border-2 border-dashed border-outline-variant p-xl text-center rounded-lg hover:bg-surface-container transition-colors cursor-pointer"
                onDragOver={e => e.preventDefault()}
                onDrop={handleFileDrop}
                onClick={() => document.getElementById('file-upload').click()}
              >
                <input type="file" id="file-upload" className="hidden" onChange={handleFileSelect} accept="image/jpeg,image/png,application/pdf" />
                <span className="material-symbols-outlined text-4xl text-on-surface-variant mb-sm">upload_file</span>
                <p className="font-semibold">{file ? file.name : "Drag & drop a file here"}</p>
                <p className="text-sm text-on-surface-variant mt-1">Accepts JPEG, PNG, PDF (up to 20MB)</p>
              </div>

              <div className="space-y-md">
                <h3 className="font-semibold border-b pb-sm">Patient Information</h3>
                
                <div className="grid grid-cols-2 gap-md">
                  <div className="col-span-2">
                    <label className="block text-xs font-semibold text-on-surface-variant mb-1">EXISTING PATIENT (OPTIONAL)</label>
                    <select 
                      className="w-full border rounded p-2"
                      value={selectedPatientId}
                      onChange={e => setSelectedPatientId(e.target.value)}
                    >
                      <option value="">-- Create New Patient --</option>
                      {patients.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                    </select>
                    <p className="text-xs text-on-surface-variant mt-2">
                      Leave as "-- Create New Patient --" to automatically extract the patient's name from the report.
                    </p>
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-md pt-md">
                <button type="button" onClick={() => navigate(-1)} className="px-6 py-2 border rounded font-semibold text-on-surface hover:bg-surface-container">Cancel</button>
                <button 
                  type="submit" 
                  disabled={!file || isUploading}
                  className="px-6 py-2 bg-primary text-on-primary rounded font-semibold disabled:opacity-50 flex items-center gap-2"
                >
                  {isUploading ? <span className="material-symbols-outlined animate-spin text-sm">sync</span> : null}
                  {isUploading ? 'Processing...' : 'Upload & Extract'}
                </button>
              </div>
            </form>
          </div>
        )}

        {step === 2 && (
          <div className="flex flex-1 pt-16 overflow-hidden">
            <section className="w-1/2 h-full flex flex-col bg-surface-container-lowest border-r border-outline-variant relative overflow-auto custom-scrollbar">
              <div className="p-md bg-white border-b border-outline-variant flex justify-between items-center sticky top-0 z-10">
                <div className="flex items-center gap-sm">
                  <span className="material-symbols-outlined text-primary">visibility</span>
                  <h2 className="text-lg font-semibold">Report Preview</h2>
                </div>
                <div className="text-sm font-semibold">{ocrData?.page_count} Page(s)</div>
              </div>
              <div className="p-xl flex flex-col gap-lg items-center bg-[#2b2d31]">
                {file?.type === 'application/pdf' ? (
                  <embed src={previewUrl} type="application/pdf" className="w-full h-[800px] bg-white" />
                ) : (
                  <img src={previewUrl} alt="Report Preview" className="max-w-full shadow-xl bg-white" />
                )}
              </div>
            </section>
            
            <section className="w-1/2 h-full bg-surface p-xl overflow-y-auto custom-scrollbar">
              <div className="mb-lg">
                <h2 className="text-xl font-bold">OCR Verification</h2>
                <p className="text-sm text-on-surface-variant">Review and correct extracted information.</p>
              </div>
              
              {saveError && (
                <div className="mb-md p-3 bg-error-container text-on-error-container rounded flex gap-2">
                  <span className="material-symbols-outlined text-sm">error</span>
                  {saveError}
                </div>
              )}

              <form className="space-y-lg" onSubmit={handleConfirm}>
                <div className="bg-white p-xl rounded-xl border border-outline shadow-sm space-y-md">
                  <h3 className="font-semibold text-lg border-b pb-sm mb-md flex justify-between items-center">
                    Document Metadata
                    {selectedPatientId && <span className="text-xs bg-secondary text-on-secondary px-2 py-1 rounded-full">Existing Patient</span>}
                  </h3>
                  
                  <div className="space-y-sm">
                    <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Patient Name</label>
                    <input 
                      className="w-full bg-white border border-outline rounded p-md" 
                      value={formData.patient_name}
                      onChange={e => setFormData({...formData, patient_name: e.target.value})}
                      disabled={!!selectedPatientId}
                      required
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-lg">
                    <div className="space-y-sm">
                      <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Report Date</label>
                      <input 
                        className="w-full bg-white border border-outline rounded p-md" 
                        value={formData.report_date}
                        onChange={e => setFormData({...formData, report_date: e.target.value})}
                        placeholder="DD/MM/YYYY or YYYY-MM-DD"
                      />
                    </div>
                    <div className="space-y-sm">
                      <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Report Type</label>
                      <select 
                        className="w-full bg-white border border-outline rounded p-md"
                        value={formData.report_type}
                        onChange={e => setFormData({...formData, report_type: e.target.value})}
                      >
                        <option value="radiography">Radiography / Imaging</option>
                        <option value="lab_panel">Lab Panel</option>
                        <option value="discharge_summary">Discharge Summary</option>
                        <option value="referral_letter">Referral Letter</option>
                        <option value="other">Other</option>
                      </select>
                    </div>
                  </div>
                  
                  <div className="grid grid-cols-2 gap-lg">
                    <div className="space-y-sm">
                      <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Doctor Name</label>
                      <input 
                        className="w-full bg-white border border-outline rounded p-md" 
                        value={formData.doctor_name}
                        onChange={e => setFormData({...formData, doctor_name: e.target.value})}
                      />
                    </div>
                    <div className="space-y-sm">
                      <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Facility Name</label>
                      <input 
                        className="w-full bg-white border border-outline rounded p-md" 
                        value={formData.facility_name}
                        onChange={e => setFormData({...formData, facility_name: e.target.value})}
                      />
                    </div>
                  </div>
                </div>

                <div className="bg-white p-xl rounded-xl border border-outline shadow-sm">
                  <h3 className="font-semibold text-lg border-b pb-sm mb-md">Report Details</h3>
                  <div className="space-y-sm text-sm">
                    <div className="grid grid-cols-3 gap-md">
                      <div>
                        <span className="text-on-surface-variant">Report ID:</span>{' '}
                        <span className="font-medium">{formData.report_patient_id || 'N/A'}</span>
                      </div>
                      <div>
                        <span className="text-on-surface-variant">Age:</span>{' '}
                        <span className="font-medium">{formData.report_age || 'N/A'}</span>
                      </div>
                      <div>
                        <span className="text-on-surface-variant">Gender:</span>{' '}
                        <span className="font-medium">{formData.report_gender || 'N/A'}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {formData.observations?.length > 0 && (
                  <div className="bg-white p-xl rounded-xl border border-outline shadow-sm">
                    <h3 className="font-semibold text-lg border-b pb-sm mb-md">Observations</h3>
                    <ul className="list-disc list-inside text-sm space-y-1">
                      {formData.observations.map((obs, i) => <li key={i}>{obs}</li>)}
                    </ul>
                  </div>
                )}

                {formData.impression?.length > 0 && (
                  <div className="bg-white p-xl rounded-xl border border-outline shadow-sm">
                    <h3 className="font-semibold text-lg border-b pb-sm mb-md">Impression</h3>
                    <ul className="list-disc list-inside text-sm space-y-1">
                      {formData.impression.map((imp, i) => <li key={i}>{imp}</li>)}
                    </ul>
                  </div>
                )}

                {formData.advice?.length > 0 && (
                  <div className="bg-white p-xl rounded-xl border border-outline shadow-sm">
                    <h3 className="font-semibold text-lg border-b pb-sm mb-md">Advice</h3>
                    <ul className="list-disc list-inside text-sm space-y-1">
                      {formData.advice.map((adv, i) => <li key={i}>{adv}</li>)}
                    </ul>
                  </div>
                )}

                <div className="pt-lg border-t border-outline-variant flex gap-md sticky bottom-0 bg-surface py-md z-10">
                  <button type="button" onClick={() => { setStep(1); setOcrData(null); }} className="flex-1 bg-surface-container-high border border-outline-variant py-md rounded font-semibold hover:bg-surface-container">
                    Cancel
                  </button>
                  <button type="submit" disabled={isSaving} className="flex-[2] bg-primary text-on-primary font-semibold py-md rounded shadow-lg flex items-center justify-center gap-sm disabled:opacity-50">
                    {isSaving ? <span className="material-symbols-outlined animate-spin">sync</span> : <span className="material-symbols-outlined">verified</span>}
                    {isSaving ? 'Saving...' : 'Confirm & Save'}
                  </button>
                </div>
              </form>
            </section>
          </div>
        )}
      </div>
    </div>
  )
}
