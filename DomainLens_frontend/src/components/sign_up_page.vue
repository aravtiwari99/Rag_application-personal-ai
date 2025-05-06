<template>
  <div class="signup-container">
    <h2>Sign Up</h2>
    <form @submit.prevent="handleSignup">
      <div>
        <label for="fullName">Full Name</label>
        <input type="text" id="fullName" v-model="fullName" required />
      </div>
      <div>
        <label for="email">Email</label>
        <input type="email" id="email" v-model="email" required />
      </div>
      <div>
        <label for="mobile">Mobile Number</label>
        <input type="tel" id="mobile" v-model="mobile" required />
      </div>
      <div>
        <label for="designation">Designation</label>
        <select id="designation" v-model="designation" required>
          <option value="manager">Manager</option>
          <option value="others">Others</option>
        </select>
      </div>
      <div>
        <label for="password">Password</label>
        <input type="password" id="password" v-model="password" required />
      </div>
      <div>
        <label for="confirmPassword">Confirm Password</label>
        <input type="password" id="confirmPassword" v-model="confirmPassword" required />
      </div>
      <button type="submit">Submit</button>
    </form>
    <p v-if="successMessage" class="success-message">{{ successMessage }}</p>
    <p>Already a user? <a @click="switchToLogin">Login here</a></p>
  </div>
</template>

<script>
export default {
  data() {
    return {
      fullName: '',
      email: '',
      mobile: '',
      designation: '',
      password: '',
      confirmPassword: '',
      successMessage: ''
    };
  },
  methods: {
    async handleSignup() {
      try {
        const response = await fetch('http://127.0.0.1:8000/signup/', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            full_name: this.fullName,
            email: this.email,
            mobile: this.mobile,
            designation: this.designation,
            password: this.password
          })
        });

        if (response.ok) {
          this.successMessage = 'Signup successful! Redirecting to login...';
          setTimeout(() => {
            this.$router.push('/login');
          }, 2000);
        } else {
          const errorData = await response.json();
          alert(errorData.detail || 'Signup failed.');
        }
      } catch (error) {
        alert('An error occurred during signup.');
      }
    },
    switchToLogin() {
      this.$router.push('/login');
    }
  }
};
</script>

<style scoped>
.signup-container {
  max-width: 600px;
  margin: 0 auto;
  padding: 20px;
  border: 1px solid #ccc;
  border-radius: 5px;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
}
.signup-container h2 {
  text-align: center;
  margin-bottom: 20px;
}
.signup-container form div {
  margin-bottom: 20px;
}
.signup-container label {
  display: block;
  margin-bottom: 5px;
}
.signup-container input,
.signup-container select {
  width: 100%;
  padding: 8px;
  box-sizing: border-box;
}
.signup-container button {
  width: 100%;
  padding: 10px;
  background-color: #007bff;
  color: white;
  border: none;
  border-radius: 5px;
  cursor: pointer;
}
.signup-container button:hover {
  background-color: #0056b3;
}
.signup-container p {
  text-align: center;
  margin-top: 20px;
}
.signup-container a {
  color: #007bff;
  cursor: pointer;
}
.signup-container a:hover {
  text-decoration: underline;
}
.success-message {
  color: green;
  text-align: center;
  margin-top: 10px;
}
</style>