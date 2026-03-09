import { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { motion } from "framer-motion";

export default function Signup() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const handleSignup = async () => {
    if (!form.username || !form.password) {
      return toast.error("All fields required");
    }

    if (form.password !== form.confirmPassword) {
      return toast.error("Passwords do not match");
    }

    if (form.password.length < 8) {
      return toast.error("Password must be at least 8 characters");
    }

    try {
      await axios.post("http://127.0.0.1:8000/api/register/", form);
      toast.success("Account created!");
      navigate("/");
    } catch {
      toast.error("Signup failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-[#0c0f1a] to-[#1a1f35] text-white">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-[#111527] p-10 rounded-2xl w-96 space-y-5 shadow-2xl"
      >
        <h2 className="text-3xl font-semibold text-center">
          Create Account
        </h2>

        <input
          placeholder="Username"
          className="w-full p-3 rounded bg-[#1b2035]"
          onChange={e => setForm({ ...form, username: e.target.value })}
        />

        <input
          placeholder="Email"
          className="w-full p-3 rounded bg-[#1b2035]"
          onChange={e => setForm({ ...form, email: e.target.value })}
        />

        <input
          type="password"
          placeholder="Password"
          className="w-full p-3 rounded bg-[#1b2035]"
          onChange={e => setForm({ ...form, password: e.target.value })}
        />

        <input
          type="password"
          placeholder="Confirm Password"
          className="w-full p-3 rounded bg-[#1b2035]"
          onChange={e =>
            setForm({ ...form, confirmPassword: e.target.value })
          }
        />

        <button
          onClick={handleSignup}
          className="w-full bg-indigo-600 py-3 rounded-lg hover:bg-indigo-700 transition"
        >
          Sign Up
        </button>

        <p
          onClick={() => navigate("/")}
          className="text-sm text-gray-400 text-center cursor-pointer"
        >
          Back to Login
        </p>
      </motion.div>
    </div>
  );
}