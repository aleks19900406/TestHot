/**
  * This fragment shader can be used for post process blurring effects.
  * The incoming texture is blurred in X direction by using a Gaussian blur.
  * The step width of the Gaussian blur can be modified by changing u_blurFactor.
  *
  * This Fragment Shader supports:
  * - Blurring the incoming image in X direction.
  * - Assignment of Texture.
  * - Blurring the image by using a configurable step width.
  */
//START INCLUDE RefEnvironment.inc
/*
 * Candera shader environment definitions.
 */
#ifndef GL_ES
// An OpenGL environment might not support precision qualifiers. Thus, define them to void.
#define lowp 
#define mediump 
#define highp 
#define precision
#endif
//END INCLUDE
precision mediump float;
/*
 * Uniforms
 */ 
uniform sampler2D u_Texture;
uniform vec2 u_TexSize;
// Spread factor: controls the distance between sampled pixels
uniform float u_Spread;
/*
 * Varyings
 */
varying mediump vec2 v_TexCoord;
/*---------------------------------- MAIN ------------------------------------*/
void main(void)
{
    mediump vec3 color = vec3(0.0);   // Accumulate the resulting color
    vec2 texOffset = 1.0 / u_TexSize; // Offset to move between texture coordinates
    texOffset *= u_Spread;             // Adjusted offset based on spread
    // Accumulate weighted color samples
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-2.0, -2.0)).rgb * 0.002915;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-1.0, -2.0)).rgb * 0.013343;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 0.0, -2.0)).rgb * 0.023425;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 1.0, -2.0)).rgb * 0.013343;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 2.0, -2.0)).rgb * 0.002915;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-2.0, -1.0)).rgb * 0.013343;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-1.0, -1.0)).rgb * 0.059912;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 0.0, -1.0)).rgb * 0.097181;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 1.0, -1.0)).rgb * 0.059912;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 2.0, -1.0)).rgb * 0.013343;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-2.0,  0.0)).rgb * 0.023425;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-1.0,  0.0)).rgb * 0.097181;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 0.0,  0.0)).rgb * 0.159154;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 1.0,  0.0)).rgb * 0.097181;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 2.0,  0.0)).rgb * 0.023425;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-2.0,  1.0)).rgb * 0.013343;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-1.0,  1.0)).rgb * 0.059912;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 0.0,  1.0)).rgb * 0.097181;
    color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 1.0,  1.0)).rgb * 0.059912;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 2.0,  1.0)).rgb * 0.013343;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-2.0,  2.0)).rgb * 0.002915;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2(-1.0,  2.0)).rgb * 0.013343;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 0.0,  2.0)).rgb * 0.023425;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 1.0,  2.0)).rgb * 0.013343;
    //color += texture2D(u_Texture, v_TexCoord + texOffset * vec2( 2.0,  2.0)).rgb * 0.002915;
    // Normalize the final color (the kernel already sums to 1)
    color *= 1.269799;
    gl_FragColor = vec4(color, 1.0);    
}