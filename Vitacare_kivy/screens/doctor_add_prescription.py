from kivy.uix.screenmanager import Screen
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.app import App
from kivy.clock import Clock
import requests

class DoctorAddPrescriptionScreen(Screen):
    def on_pre_enter(self):
        try:
            self.ids.medicine_input.text = ""
            self.ids.dosage_input.text = ""
            self.ids.notes_input.text = ""
        except Exception:
            pass

    def show_popup(self, message):
        Popup(title="Prescription", content=Label(text=message, color=(0,0,0,1)),
              size_hint=(0.8, 0.4)).open()
              
    def _navigate_back(self):
        """Safely navigate back to the home screen."""
        try:
            if hasattr(self, 'manager') and hasattr(self.manager, 'current'):
                self.manager.current = 'doctor_home'
        except Exception as e:
            print(f"Error during navigation: {str(e)}")
            import traceback
            traceback.print_exc()

    def add_prescription(self):
        try:
            print("=== DEBUG: Starting add_prescription ===")
            # Get authentication and appointment details
            token = getattr(self.manager, "access_token", None)
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            
            # Debug log manager attributes
            print("Manager attributes:", [attr for attr in dir(self.manager) 
                                       if not attr.startswith('__')])
            
            appointment_id = getattr(self.manager, "current_appointment_id", None)
            doctor_email = getattr(self.manager, "doctor_email", None)
            patient_id = getattr(self.manager, "current_patient_id", None)
            
            print(f"Current IDs - Appointment: {appointment_id}, Doctor: {doctor_email}, Patient: {patient_id}")

            # Get form data
            medicine = self.ids.medicine_input.text.strip()
            dosage = self.ids.dosage_input.text.strip()
            notes = self.ids.notes_input.text.strip()

            # Validate required fields
            if not medicine or not dosage:
                self.show_popup("Medicine and dosage are required.")
                return
                
            missing_fields = []
            if not appointment_id:
                missing_fields.append("appointment_id")
            if not doctor_email:
                missing_fields.append("doctor_email")
            if not patient_id:
                missing_fields.append("patient_id")
                
            if missing_fields:
                error_msg = "Missing required information. Please try again from the appointment details.\n"
                error_msg += f"Missing: {', '.join(missing_fields)}"
                self.show_popup(error_msg)
                return

            # Validate required fields
            medicine = self.ids.medicine_input.text.strip()
            dosage = self.ids.dosage_input.text.strip()
            notes = self.ids.notes_input.text.strip()

            if not medicine or not dosage:
                self.show_popup("Medicine and dosage are required.")
                return

            # Debug log the values
            print(f"Debug - appointment_id: {appointment_id}")
            print(f"Debug - doctor_email: {doctor_email}")
            print(f"Debug - patient_id: {patient_id}")
            
            # Check which fields are missing
            missing_fields = []
            if not appointment_id:
                missing_fields.append("appointment_id")
            if not doctor_email:
                missing_fields.append("doctor_email")
            if not patient_id:
                missing_fields.append("patient_id")
                
            if missing_fields:
                self.show_popup(f"Missing required information: {', '.join(missing_fields)}\n\nPlease try again from the appointment details.")
                # Navigate back to prevent user from being stuck
            # Prepare request data
            data = {
                "appointment_id": str(appointment_id),  # Ensure it's a string
                "doctor_email": str(doctor_email),
                "patient_id": str(patient_id),
                "medication": medicine,  # Changed from medicine_name to medication
                "dosage": dosage,
                "notes": notes,
                "status": "active"
            }
            
            # Log the request for debugging
            print("=== Sending prescription data ===")
            for key, value in data.items():
                print(f"{key}: {value} ({type(value).__name__})")
            
            # Make the API request
            url = "http://127.0.0.1:8000/api/medical/prescriptions/create/"
            print(f"Sending POST request to: {url}")
            print(f"Headers: {headers}")
            
            try:
                response = requests.post(url, json=data, headers=headers, timeout=10)
                print(f"Response status code: {response.status_code}")
                print(f"Response content: {response.text}")
                
                # Handle successful response
                if response.status_code in (200, 201):
                    try:
                        # Clear the form
                        self.ids.medicine_input.text = ""
                        self.ids.dosage_input.text = ""
                        self.ids.notes_input.text = ""
                        
                        # Show success message
                        self.show_popup("✅ Prescription added successfully!")
                        
                        # Navigate back to home screen after a short delay
                        Clock.schedule_once(lambda dt: self._navigate_back(), 1.5)
                        return
                    except Exception as e:
                        print(f"Error in success handling: {str(e)}")
                        import traceback
                        traceback.print_exc()
                        # Still try to navigate back even if something went wrong with cleanup
                        if hasattr(self.manager, 'current'):
                            self.manager.current = 'doctor_home'
                
                # Handle error responses
                error_msg = f"❌ Error saving prescription (Status: {response.status_code})\n\n"
                try:
                    error_data = response.json()
                    print(f"Error response JSON: {error_data}")
                    
                    # Handle different error response formats
                    if 'detail' in error_data:
                        error_msg += f"Detail: {error_data['detail']}\n"
                    if 'error' in error_data:
                        error_msg += f"Error: {error_data['error']}\n"
                    # Handle field-specific errors
                    if isinstance(error_data, dict):
                        for field, messages in error_data.items():
                            if field not in ['detail', 'error']:
                                error_msg += f"{field}: {', '.join(messages) if isinstance(messages, list) else messages}\n"
                except ValueError:
                    error_msg += f"Response: {response.text[:200]}\n"
                
                self.show_popup(error_msg.strip())
                
            except requests.exceptions.Timeout:
                self.show_popup("⏱️ Request timed out. Please check your connection and try again.")
            except requests.exceptions.ConnectionError:
                self.show_popup("🔌 Connection error. Please check your internet connection.")
            except requests.exceptions.RequestException as e:
                self.show_popup(f"🌐 Network error: {str(e)}")
            except Exception as e:
                self.show_popup(f"❌ An unexpected error occurred: {str(e)}")
                import traceback
                traceback.print_exc()
                
        except Exception as e:
            self.show_popup(f"An unexpected error occurred: {str(e)}")
            import traceback
            print(f"Unexpected error: {traceback.format_exc()}")