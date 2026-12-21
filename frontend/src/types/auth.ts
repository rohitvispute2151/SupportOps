export interface AuthCustomer {
  customerId: string;
  email: string;
  fullName: string;
}

export interface SignupPayload {
  email: string;
  password: string;
  full_name: string;
  phone?: string;
  company_name?: string;
}

export interface SigninPayload {
  email: string;
  password: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  customer_id: string;
  email: string;
  full_name: string;
}

export interface CustomerMeResponse {
  customer_id: string;
  email: string;
  full_name: string;
  status: string;
}
