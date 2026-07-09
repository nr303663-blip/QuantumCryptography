import streamlit as st
from PIL import Image
import numpy as np
import csv
import os
import qrcode
import io
import cv2  

CREDENTIALS_FILE = "user_credentials.csv"

def create_credentials_file():
    if not os.path.exists(CREDENTIALS_FILE):
        with open(CREDENTIALS_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["username", "password"])

create_credentials_file()


def register_user(username, password):
    if not username or not password:
        st.error("Username and password required")
        return
    with open(CREDENTIALS_FILE, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([username, password])
    st.success("Registration successful. Please log in.")

def login_user(username, password):
    with open(CREDENTIALS_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row.get("username") == username and row.get("password") == password:
                return True
    return False

def bb84_key_exchange(length):
    alice_bits = np.random.randint(2, size=length, dtype=np.uint8)
    alice_bases = np.random.randint(2, size=length, dtype=np.uint8)
    bob_bases = np.random.randint(2, size=length, dtype=np.uint8)
    bob_results = [alice_bits[i] if alice_bases[i] == bob_bases[i] else np.random.randint(2) for i in range(length)]
    return alice_bits, alice_bases, bob_bases, np.array(bob_results, dtype=np.uint8)

def encrypt_message(message, key):
    key = list(map(int, key))
    encrypted = ''.join(chr(ord(message[i]) ^ key[i % len(key)]) for i in range(len(message)))
    return encrypted

def decrypt_message(encrypted_message, key):
    key = list(map(int, key))
    decrypted = ''.join(chr(ord(encrypted_message[i]) ^ key[i % len(key)]) for i in range(len(encrypted_message)))
    return decrypted

def generate_qkd_key_pair(image_shape):
    key_length = image_shape[0] * image_shape[1] * (3 if len(image_shape) == 3 else 1)
    sender_key = np.random.randint(0, 256, size=key_length, dtype=np.uint8)
    receiver_key = np.random.randint(0, 256, size=key_length, dtype=np.uint8)
    return sender_key, receiver_key

def encrypt_image_qkd(image_bytes, qkd_key):
    if isinstance(image_bytes, np.ndarray):
        b = image_bytes.tobytes()
    else:
        b = bytes(image_bytes)
    out = bytearray(len(b))
    for i in range(len(b)):
        out[i] = b[i] ^ int(qkd_key[i % len(qkd_key)])
    return bytes(out)

def decrypt_image_qkd(encrypted_bytes, qkd_key, image_shape):
    b = encrypted_bytes
    out = bytearray(len(b))
    for i in range(len(b)):
        out[i] = b[i] ^ int(qkd_key[i % len(qkd_key)])
    arr = np.frombuffer(bytes(out), dtype=np.uint8)
    return arr.reshape(image_shape)

def generate_qr_code(shared_key_str):
    qr = qrcode.QRCode(
        version=3,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=5,
        border=2,
    )
    qr.add_data(shared_key_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="green", back_color="white")
    return img


def main():
    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("username", "")
    st.session_state.setdefault("encrypted_message_sent", False)
    st.session_state.setdefault("uploaded_image_bytes", None)
    st.session_state.setdefault("shared_key", None)

    st.sidebar.title("Authentication")
    if not st.session_state.logged_in:
        st.title("🔒 Lock Chat")
        st.subheader("A platform that encrypts your messages with Quantum Key Distribution (QKD).")
       

        option = st.sidebar.radio("Choose an option", ("Login", "Register"))
        if option == "Register":
            new_username = st.sidebar.text_input("Username", key="reg_user")
            new_password = st.sidebar.text_input("Password", type="password", key="reg_pwd")
            if st.sidebar.button("Register"):
                register_user(new_username, new_password)

        elif option == "Login":
            username = st.sidebar.text_input("Username", key="login_user")
            password = st.sidebar.text_input("Password", type="password", key="login_pwd")
            if st.sidebar.button("Login"):
                ok = login_user(username, password)
                if ok:
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.success(f"Welcome, {username}! You are now logged in.")
                    st.experimental_rerun()
                else:
                    st.error("Invalid username or password. Please try again.")
    else:
        if st.sidebar.button("Logout"):
            st.session_state.logged_in = False
            st.experimental_rerun()

    if st.session_state.logged_in:
        st.sidebar.title("Navigation")
        navigation_option = st.sidebar.radio("Go to:", ("Secure Chat Interface", "Image Encryption and Decryption"))

        if navigation_option == "Secure Chat Interface":
            st.subheader("Secure Chat Interface")
            st.write(f"Welcome to the Secure Chat Interface, {st.session_state.username}!")

            message_to_send = st.text_area("Type your message here to send:", key="message_input")
            if st.button("Send Message"):
                if not message_to_send:
                    st.error("Enter a message first.")
                else:
                    shared_key = bb84_key_exchange(len(message_to_send))[0].tolist()
                    encrypted_message = encrypt_message(message_to_send, shared_key)
                    st.session_state.shared_key = shared_key
                    st.session_state.encrypted_message = encrypted_message
                    st.session_state.encrypted_message_sent = True

                    qr_code_img = generate_qr_code(''.join(map(str, shared_key)))
                    img_byte_arr = io.BytesIO()
                    qr_code_img.save(img_byte_arr, format='PNG')
                    img_byte_arr.seek(0)
                    st.image(img_byte_arr, caption="QR Code for Shared Key", use_column_width=False)

                    st.success("Message encrypted and sent (simulated).")

            if st.session_state.encrypted_message_sent:
                st.write("Encrypted Message:", st.session_state.encrypted_message)
                st.write("Shared Key (as digits):", ''.join(map(str, st.session_state.shared_key)))

            encrypted_message_received = st.text_input("Enter the encrypted message received:", key="enc_recv")
            shared_key_received = st.text_input("Enter the shared key received (digits):", key="key_recv")
            if st.button("Decrypt Message"):
                if not encrypted_message_received:
                    st.error("Please enter the encrypted message.")
                else:
                    try:
                        key_list = list(map(int, list(shared_key_received.strip())))
                        decrypted_message = decrypt_message(encrypted_message_received, key_list)
                        st.write("Decrypted message:", decrypted_message)
                        st.success("Message decrypted successfully!")
                    except Exception as e:
                        st.error(f"Decryption failed: {e}")

        elif navigation_option == "Image Encryption and Decryption":
            st.subheader("Image Encryption and Decryption")
            st.title("Secure Image Transfer (simulated QKD)")

            uploaded_file = st.file_uploader("Upload an image to send", type=["jpg", "png", "jpeg"], key="uploader")
            if uploaded_file is not None:
                image_bytes = uploaded_file.read()
                st.session_state.uploaded_image_bytes = image_bytes
                image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                st.image(image, caption="Original Image", use_column_width=True)
                image_arr = np.array(image)

                if st.button("Send Image"):
                    try:
                        sender_key, receiver_key = generate_qkd_key_pair(image_arr.shape)
                        enc_bytes = encrypt_image_qkd(image_arr.flatten(), sender_key)
                        st.session_state.encrypted_image_bytes = enc_bytes
                        st.session_state.sender_key = sender_key.tolist()
                        st.success("Image uploaded and encrypted successfully!")
                        st.text_area("Encryption Key (copy this to receiver)", " ".join(map(str, sender_key.tolist())), height=120)
                    except Exception as e:
                        st.error(f"Encryption error: {e}")
            else:
                st.info("Upload an image to enable image encryption.")

            decryption_key_text = st.text_input("Enter decryption key (space-separated ints):", key="dec_key")
            if st.button("Receive Image"):
                try:
                    if st.session_state.get("encrypted_image_bytes", None) is None:
                        st.error("No encrypted image found. Ensure the sender clicked 'Send Image'.")
                    elif not decryption_key_text:
                        st.error("Please paste the decryption key.")
                    else:
                        if st.session_state.uploaded_image_bytes is None:
                            st.error("Original image data not available. The uploader must upload the image in this session.")
                        else:
                            orig = Image.open(io.BytesIO(st.session_state.uploaded_image_bytes)).convert("RGB")
                            shape = np.array(orig).shape
                            key_list = list(map(int, decryption_key_text.strip().split()))
                            decrypted_arr = decrypt_image_qkd(st.session_state.encrypted_image_bytes, key_list, shape)
                            decrypted_img = Image.fromarray(decrypted_arr.astype(np.uint8))
                            st.image(decrypted_img, caption="Decrypted Image", use_column_width=True)
                            st.success("Image decrypted successfully!")
                except Exception as e:
                    st.error(f"Decryption error: {e}")

if __name__ == "__main__":
    main()
